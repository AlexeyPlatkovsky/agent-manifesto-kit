#!/usr/bin/env python3
"""Local inventory of unreviewed Codex, Claude Code and agy session content; only finish advances reviewed byte offsets."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from providers import NAMES, Codex, adapter, belongs, current, default_roots, log_size, open_log, read  # noqa: E402


def atomic_json(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def locked(state_dir):
    state_dir = Path(state_dir).resolve()
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state_dir / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield state_dir


def load_state(directory, project=None):
    path = directory / 'state.json'
    state = json.loads(path.read_text()) if path.exists() else {
        'version': 2, 'project': str(project), 'sessions': {}, 'reports': []}
    if state.get('version') == 1:
        # Version 1 reviewed Codex only; its checkpoints keep their bytes under provider:id keys.
        state['sessions'] = {'codex:' + sid: value for sid, value in state['sessions'].items()}
        state['version'] = 2
    if state['version'] != 2 or (project and state['project'] != str(project)):
        raise ValueError('State belongs to another project or unsupported version')
    return state


def digest(path, end):
    h = hashlib.sha256()
    with open_log(path) as f:
        left = end
        while left:
            chunk = f.read(min(left, 1024 * 1024))
            if not chunk:
                raise ValueError('Log was truncated: ' + str(path))
            h.update(chunk)
            left -= len(chunk)
    return h.hexdigest()


def records(path, start=0, end=None, check=Codex.check):
    return read(path, start, end, check)


def metadata(path):
    """Codex session_meta payload; kept for callers of the version 1 helper."""
    first = next(records(path), None)
    if not first or first[2].get('type') != 'session_meta':
        raise ValueError('Missing complete Codex session_meta: ' + str(path))
    return first[2]['payload']


def sources(roots):
    """Accept (provider, directory) pairs; a bare directory is a Codex root, as in version 1."""
    result = []
    for root in roots:
        name, directory = root if isinstance(root, tuple) else ('codex', root)
        if name not in NAMES:
            raise ValueError('Unknown provider: ' + str(name))
        result.append((name, Path(directory).expanduser().resolve()))
    return result


def legacy_row(row):
    """Fill provider fields of a version 1 batch row (Codex only)."""
    return {'provider': 'codex', 'native_id': row['session'], **row}


def prepare(project, roots, state_dir, limit=None, session=None):
    """Freeze every not-yet-reviewed complete record of the project's sessions, across providers.

    A session whose reviewed prefix already reaches its end contributes no range; a partly reviewed one
    contributes only the bytes after its checkpoint. `limit` (records) and `session` (provider:id or id,
    one or a list) are deliberate narrowing, not the default."""
    project = Path(project).resolve()
    if not project.is_dir() or (limit is not None and limit < 1):
        raise ValueError('Existing project and positive event limit required')
    wanted = {session} if isinstance(session, str) else set(session or [])
    roots = sources(roots)
    selected = sorted({name for name, _ in roots}, key=NAMES.index)
    with locked(state_dir) as directory:
        state = load_state(directory, project)
        found, warnings, adapters = {}, [], {name: adapter(name) for name in selected}
        if not roots:
            warnings.append('No log directories selected')
        for name, root in roots:
            source = adapters[name]
            if not root.is_dir():
                warnings.append(f'Unavailable {name} log directory: {root}')
                continue
            paths, notes = source.candidates(root, project)
            warnings.extend(notes)
            for path in paths:
                try:
                    meta = source.metadata(path)
                except ValueError:
                    # A previously reviewed file must never silently disappear on corruption.
                    if any(s.get('path') and current(s['path']) == path for s in state['sessions'].values()):
                        raise
                    warnings.append(f'Unrecognized/incomplete {name} log: {path}')
                    continue
                if not any(belongs(cwd, project) for cwd in meta['cwd']):
                    continue
                sid = name + ':' + meta['id']
                if sid in found and found[sid][1] != path:
                    raise ValueError('Duplicate session id; use non-overlapping log roots: ' + sid)
                found[sid] = (name, path, meta)
        chosen = set()
        for want in wanted:
            matches = [sid for sid in found if want in (sid, sid.split(':', 1)[1])]
            if len(matches) > 1:
                raise ValueError(f'Session id {want} exists for several providers; use provider:id')
            if not matches:
                raise ValueError('Requested session not found in project: ' + want)
            chosen.add(matches[0])
        ranges, inventory = [], []
        remaining = limit  # None: no cap
        for sid, (name, path, meta) in sorted(found.items(), key=lambda pair: (pair[1][2].get('created') or '', pair[0])):
            source = adapters[name]
            parent = name + ':' + meta['parent'] if meta.get('parent') else None
            old = state['sessions'].get(sid, {})
            start = old.get('end', 0)
            if old:
                try:
                    same = digest(path, start) == old['sha256']
                except ValueError:
                    same = False
                if not same:
                    raise ValueError('Reviewed prefix changed or was truncated; preserve state and investigate: '
                                     + sid + '.' + source.rewrite_hint)
            size = log_size(path)
            entry = {'session': sid, 'provider': name, 'parent': parent, 'subagent': meta['subagent'],
                     'created': meta.get('created'), 'reviewed_bytes': start, 'available_bytes': size,
                     'status': 'reviewed' if start == size else 'pending'}
            inventory.append(entry)
            if (remaining is not None and remaining <= 0) or (chosen and sid not in chosen):
                continue
            end, count = start, 0
            for _, stop, _ in records(path, start, size, source.check):
                end, count = stop, count + 1
                if remaining is not None and count >= remaining:
                    break
            if count:
                ranges.append({'session': sid, 'provider': name, 'native_id': meta['id'], 'path': str(path),
                               'start': start, 'end': end, 'events': count, 'sha256': digest(path, end),
                               'parent': parent, 'subagent': meta['subagent'], 'agent': meta.get('agent'),
                               'created': meta.get('created')})
                if meta.get('history_start') is not None:
                    ranges[-1]['history_start'] = meta['history_start']  # Codex: first record of the child's own work
                repeats = source.repeats(path, start, end)
                if repeats:
                    ranges[-1]['repeats'] = repeats  # records written again; evidence leaves them out
                if remaining is not None:
                    remaining -= count
            elif start < size:
                entry['status'] = 'incomplete_tail'  # only an unfinished last line is new; retried next time
        missing = sorted(sid for sid in state['sessions'] if sid.split(':', 1)[0] in selected and sid not in found)
        warnings.extend('Previously reviewed session not found: ' + sid for sid in missing)
        by_provider = {name: {'sessions': sum(1 for e in inventory if e['provider'] == name),
                              'with_new_content': sum(1 for r in ranges if r['provider'] == name)} for name in selected}
        summary = {'sessions': len(inventory),
                   'with_new_content': len(ranges),
                   'already_reviewed': sum(1 for e in inventory if e['status'] == 'reviewed'),
                   'new_records': sum(r['events'] for r in ranges),
                   'new_bytes': sum(r['end'] - r['start'] for r in ranges),
                   'by_provider': by_provider,
                   'capped': limit is not None or bool(wanted)}
        batch = {'version': 2, 'id': uuid.uuid4().hex, 'project': str(project), 'providers': selected,
                 'created': datetime.now(timezone.utc).isoformat(), 'summary': summary, 'ranges': ranges,
                 'inventory': inventory, 'warnings': warnings}
        path = directory / ('batch-' + batch['id'] + '.json')
        atomic_json(path, batch)
        if not (directory / 'state.json').exists():
            atomic_json(directory / 'state.json', state)
        return {'batch': str(path), **batch}


def finish(state_dir, batch_path, report_path):
    report = Path(report_path).read_text()
    batch = json.loads(Path(batch_path).read_text())
    structured = None
    is_json = Path(report_path).suffix.lower() == '.json'
    if is_json:
        from report import validate
        structured = json.loads(report)
    elif not report.strip() or '|' not in report:
        raise ValueError('A nonempty Markdown table report is required')
    with locked(state_dir) as directory:
        state = load_state(directory, batch['project'])
        if is_json:
            validate(structured, batch, state)
        if batch.get('version') != 2:
            raise ValueError('Batch from an older helper version; prepare again')
        if not batch['ranges']:
            raise ValueError('No review ranges')
        for row in batch['ranges']:
            old = state['sessions'].get(row['session'], {})
            if old.get('end', 0) != row['start']:
                raise ValueError('Stale batch; prepare again without overwriting newer review')
            if row['end'] <= row['start'] or digest(row['path'], row['end']) != row['sha256']:
                raise ValueError('Log changed since prepare; no checkpoint advanced')
        # Report and all checkpoints share one atomic state write.
        state['reports'].append({'batch': batch['id'], 'created': datetime.now(timezone.utc).isoformat(),
                                 'ranges': batch['ranges'], **({'report': structured} if is_json else {'markdown': report})})
        for row in batch['ranges']:
            state['sessions'][row['session']] = {k: row[k] for k in ('end', 'sha256', 'path')}
        atomic_json(directory / 'state.json', state)
        return {'reviewed_ranges': len(batch['ranges']), 'state': str(directory / 'state.json')}


def redact(text):
    text = re.sub(r'(?i)(bearer\s+)[\w.\-]+', r'\1[REDACTED]', text)
    text = re.sub(r'\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,})\b', '[REDACTED]', text)
    text = re.sub(r"""(?i)((?:["']?(?:api[_-]?key|access[_-]?token|password|secret)["']?)\s*[=:]\s*)("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;}]+)""", r'\1[REDACTED]', text)
    text = re.sub(r'gAAAAA[A-Za-z0-9_=-]{60,}', '[OPAQUE ENCRYPTED VALUE]', text)
    return re.sub(r'data:[^\s;]+;base64,[A-Za-z0-9+/=]+', '[BINARY DATA]', text)


# Every evidence item carries these fields, null when they do not apply to its event.
SHAPE = ('event', 'role', 'tool', 'call_id', 'model', 'text', 'truncated')


def evidence(batch_path, session, offset=None, limit=50, chars=2500, output_chars=None):
    batch = json.loads(Path(batch_path).read_text())
    rows = [legacy_row(r) for r in batch['ranges']]
    row = next((r for r in rows if r['session'] == session), None)
    if row is None:
        matches = [r for r in rows if r['native_id'] == session]
        if len(matches) > 1:
            raise ValueError(f'Session id {session} exists for several providers; use provider:id')
        row = matches[0] if matches else None
    if output_chars is None:
        output_chars = chars
    if row is None or limit < 1 or chars < 1 or output_chars < 1:
        raise ValueError('Select a batch session and positive limits')
    if digest(row['path'], row['end']) != row['sha256']:
        raise ValueError('Log changed since prepare')
    start = row['start'] if offset is None else offset
    if not row['start'] <= start < row['end']:
        raise ValueError('Offset is outside this batch range')
    source = adapter(row['provider'])
    context = source.context()
    replay = source.replay_from(row['path'], start)
    if replay is not None:
        for _, _, event in records(row['path'], replay, start, source.check):
            source.items(event, row, context)  # rebuild call pairing up to this page
    repeats = set(row.get('repeats', ()))
    items, count, stop = [], 0, start
    for begin, end, event in records(row['path'], start, row['end'], source.check):
        page = []
        if begin not in repeats:
            inherited = source.inherited(event, row)
            for item in source.items(event, row, context):
                entry = {'offset': begin, 'end': end, 'timestamp': source.timestamp(event),
                         **dict.fromkeys(SHAPE), **item, 'inherited_context': inherited}
                if entry['text'] is not None:
                    cap = output_chars if item['event'] == 'tool_output' else chars
                    text = redact(entry['text'])
                    entry['text'] = text[:cap]
                    entry['truncated'] = len(text) > cap
                page.append(entry)
        if items and len(items) + len(page) > limit:
            break  # pages end at record boundaries; this record starts the next page
        items.extend(page)
        count, stop = count + 1, end
        if len(items) >= limit:
            break
    return {'session': row['session'], 'provider': row['provider'], 'start': start, 'next_offset': stop,
            'done': stop == row['end'], 'records_scanned': count, 'items': items}


def log_roots(logs, providers):
    names = providers or list(NAMES)
    if not logs:
        return default_roots(names)
    roots = []
    for value in logs:
        name, separator, directory = value.partition('=')
        if not separator or name not in NAMES:
            name, directory = 'codex', value
        if name in names:
            roots.append((name, Path(directory)))
    return roots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--project', type=Path, required=True)
    prep.add_argument('--provider', action='append', choices=NAMES,
                      help='Review only this provider; repeatable (default: codex, claude and agy)')
    prep.add_argument('--logs', action='append',
                      help='Log directory as provider=directory (codex, claude, agy); a bare directory is codex; repeatable')
    prep.add_argument('--state-dir', type=Path)
    prep.add_argument('--limit', type=int, help='Deliberate cap on complete records (default: all unreviewed)')
    prep.add_argument('--session', action='append', help='Restrict to provider:id or an unambiguous id; repeatable (default: all)')
    show = sub.add_parser('evidence')
    show.add_argument('--batch', type=Path, required=True)
    show.add_argument('--session', required=True, help='provider:id from the batch, or an unambiguous id')
    show.add_argument('--offset', type=int)
    show.add_argument('--limit', type=int, default=50)
    show.add_argument('--chars', type=int, default=2500)
    show.add_argument('--output-chars', type=int, help='Separate, usually smaller cap for tool outputs')
    done = sub.add_parser('finish')
    done.add_argument('--state-dir', type=Path, required=True)
    done.add_argument('--batch', type=Path, required=True)
    done.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            result = prepare(args.project, log_roots(args.logs, args.provider),
                             args.state_dir or args.project / '.cache/self-reflection', args.limit, args.session)
        elif args.command == 'evidence':
            result = evidence(args.batch, args.session, args.offset, args.limit, args.chars, args.output_chars)
        else:
            result = finish(args.state_dir, args.batch, args.report)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f'Reflection stopped: {error}\n')


if __name__ == '__main__':
    main()
