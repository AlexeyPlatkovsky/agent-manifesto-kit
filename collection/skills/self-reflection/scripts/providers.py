#!/usr/bin/env python3
"""Session-log adapters for Self Reflection: Codex JSONL, Claude Code transcripts and agy (Antigravity CLI).

Each adapter finds a provider's session files for a project, validates their JSONL records and turns them
into one evidence/metrics model. All three providers append records, so reviewed positions stay byte
offsets in the source file."""
import atexit
from collections import deque
from contextlib import closing, contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
from urllib.parse import unquote, urlparse

NAMES = ('codex', 'claude', 'agy')
# Normalised per provider: input excludes cache reads and writes; reasoning is a part of output.
TOKEN_KEYS = ('input_tokens', 'cache_read_input_tokens', 'cache_write_input_tokens',
              'output_tokens', 'reasoning_output_tokens')
INVALID = object()  # a usage record that exists but cannot be counted


# Codex replaces a log that nobody wrote to for 7 days with `<name>.jsonl.zst` and turns it back into `.jsonl` when the
# session is resumed. Offsets and hashes always refer to the uncompressed bytes, so checkpoints survive both changes.
ZST = '.zst'
_unpacked = {'source': None, 'file': None}


def zstd_reader():
    """A context manager that opens a .zst file as a byte stream, or None without Python 3.14+ and the zstd command."""
    try:
        from compression import zstd
    except ImportError:
        zstd, command = None, shutil.which('zstd')
        if command is None:
            return None

    @contextmanager
    def stream(path):
        damaged = ValueError('Damaged compressed log: ' + str(path))
        if zstd:
            try:
                with zstd.open(path, 'rb') as data:
                    yield data
            except (EOFError, zstd.ZstdError) as error:
                raise damaged from error
            return
        process = subprocess.Popen([command, '-dcq', '--', str(path)], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            yield process.stdout
            # The exit code counts only when the caller read to the end.
            if not process.stdout.read(1) and process.wait():
                raise damaged
        finally:
            process.stdout.close()
            process.kill()
            process.wait()
    return stream


def current(path):
    """The log itself, or the form Codex has turned it into since its path was recorded."""
    path = Path(path)
    other = path.with_name(path.name[:-len(ZST)] if path.name.endswith(ZST) else path.name + ZST)
    return other if not path.exists() and other.exists() else path


def open_log(path):
    """Open a log for reading bytes. A compressed one is unpacked to a private temporary file; only the last is kept."""
    path = current(path)
    if path.suffix != ZST:
        return path.open('rb')
    stat = path.stat()
    source = (str(path), stat.st_size, stat.st_mtime_ns)
    if _unpacked['source'] != source:
        stream = zstd_reader()
        if stream is None:
            raise ValueError('Compressed log needs Python 3.14+ or the zstd command: ' + str(path))
        discard()
        fd, name = tempfile.mkstemp(prefix='self-reflection-', suffix='.jsonl')
        _unpacked['file'] = name
        with os.fdopen(fd, 'wb') as out, stream(path) as data:
            shutil.copyfileobj(data, out, 1 << 20)
        _unpacked['source'] = source
    return open(_unpacked['file'], 'rb')


@atexit.register
def discard():
    if _unpacked['file'] and os.path.exists(_unpacked['file']):
        os.unlink(_unpacked['file'])
    _unpacked.update(source=None, file=None)


def log_size(path):
    with open_log(path) as f:
        return f.seek(0, os.SEEK_END)


def first_line(path):
    """The first line without unpacking the rest."""
    path = current(path)
    if path.suffix != ZST:
        with path.open('rb') as f:
            return f.readline()
    stream = zstd_reader()
    if stream is None:
        return b''
    with stream(path) as data:
        return data.readline()


def read(path, start=0, end=None, check=None):
    """Yield (offset, end, record) for complete lines; an unfinished last line is left for the next run."""
    with open_log(path) as f:
        f.seek(start)
        while end is None or f.tell() < end:
            offset = f.tell()
            line = f.readline() if end is None else f.readline(end - offset)
            if not line or not line.endswith(b'\n'):
                break  # A live writer may not have completed this record yet.
            try:
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError('Expected a JSON object')
                if check:
                    check(value)
            except (ValueError, UnicodeError) as error:
                raise ValueError(f'Invalid record at {path}:{offset}: {error}') from error
            yield offset, f.tell(), value


def lines_before(path, end, chunk=1 << 16):
    """Yield (offset, line) for the complete lines that end at or before `end`, last line first."""
    with open_log(path) as f:
        pos, rest = end, b''
        while pos > 0:
            size = min(chunk, pos)
            pos -= size
            f.seek(pos)
            rest = f.read(size) + rest
            cut = 0
            if pos > 0:
                cut = rest.find(b'\n') + 1  # bytes before the first newline may belong to an earlier line
                if not cut:
                    continue
            lines, offset, found = rest[cut:].split(b'\n')[:-1], pos + cut, []
            for line in lines:
                found.append((offset, line))
                offset += len(line) + 1
            yield from reversed(found)
            rest = rest[:cut]


def belongs(cwd, project):
    return Path(cwd).resolve().is_relative_to(project)


def text_of(content):
    if content is None:
        return ''
    if isinstance(content, list):
        return '\n'.join(c.get('text', '') for c in content if isinstance(c, dict) and isinstance(c.get('text'), str))
    return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)


def count(value):
    return value if type(value) is int and value >= 0 else None


def earlier(stamp, created):
    try:
        return datetime.fromisoformat(stamp.replace('Z', '+00:00')) < datetime.fromisoformat(created.replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return str(stamp) < str(created)


class Codex:
    name = 'codex'
    spawn_tools = {'collaboration.spawn_agent'}
    conflict = 'raise'
    rewrite_hint = ''

    @staticmethod
    def replay_from(path, start):
        return None  # evidence needs no state from before the page

    @staticmethod
    def repeats(path, start, end):
        return []

    @staticmethod
    def roots():
        home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
        return [home / 'sessions', home / 'archived_sessions']

    @staticmethod
    def check(value):
        if not isinstance(value.get('payload'), dict):
            raise ValueError('Expected an event object with payload')

    def candidates(self, root, project):
        plain = sorted(root.rglob('*.jsonl'))
        known = {str(p) for p in plain}
        packed = [p for p in sorted(root.rglob('*.jsonl' + ZST)) if str(p)[:-len(ZST)] not in known]
        if packed and zstd_reader() is None:
            return plain, [f'{len(packed)} compressed Codex logs under {root} were not read; they need Python 3.14+ or the zstd command']
        return plain + packed, []

    def metadata(self, path):
        line = first_line(path)
        try:
            first = json.loads(line) if line.endswith(b'\n') else None
        except (ValueError, UnicodeError) as error:
            raise ValueError(f'Invalid record at {path}:0: {error}') from error
        if not isinstance(first, dict) or first.get('type') != 'session_meta' or not isinstance(first.get('payload'), dict):
            raise ValueError('Missing complete Codex session_meta: ' + str(path))
        meta = first['payload']
        if not meta.get('id') or not meta.get('cwd'):
            raise ValueError('Session metadata needs id and cwd: ' + str(path))
        source = meta.get('source')
        return {'id': meta['id'], 'cwd': [meta['cwd']], 'parent': codex_parent(meta), 'agent': None,
                'subagent': bool(meta.get('parent_thread_id') or isinstance(source, dict) and source.get('subagent')),
                'created': meta.get('timestamp'), 'history_start': meta.get('subagent_history_start_ordinal')}

    @staticmethod
    def timestamp(event):
        return event.get('timestamp')

    @staticmethod
    def context():
        return None

    def inherited(self, event, row):
        # Copied pre-spawn history is context, not additional child work.
        if not (row.get('parent') or row.get('subagent')):
            return False
        if type(row.get('history_start')) is int and type(event.get('ordinal')) is int:
            return event['ordinal'] < row['history_start']  # the copies carry the child's start time
        stamp, created = event.get('timestamp'), row.get('created')
        return not stamp or not created or earlier(stamp, created)

    def items(self, event, row, ctx):
        payload, kind = event['payload'], event.get('type')
        subtype = payload.get('type')
        item = {'kind': kind, 'type': subtype}
        if kind == 'response_item' and subtype in ('message', 'agent_message'):
            item.update(event='message', role=payload.get('role', payload.get('author')),
                        channel=payload.get('channel'), text=text_of(payload.get('content', [])))
        elif kind == 'response_item' and subtype in ('function_call', 'custom_tool_call'):
            item.update(event='tool_call', tool=codex_tool(payload), call_id=payload.get('call_id'),
                        text=str(payload.get('arguments', payload.get('input', ''))))
        elif kind == 'response_item' and subtype in ('function_call_output', 'custom_tool_call_output'):
            item.update(event='tool_output', call_id=payload.get('call_id'), text=text_of(payload.get('output', '')))
        elif kind == 'turn_context':
            item.update(event='turn', model=payload.get('model'), effort=payload.get('effort'))
        elif kind == 'event_msg' and subtype in ('task_started', 'task_complete', 'turn_aborted'):
            item.update(event='turn', duration_ms=payload.get('duration_ms'), text=payload.get('reason'))
        else:
            # Do not emit instruction blobs, duplicate item_completed, reasoning or credentials.
            return []
        return [item]

    @staticmethod
    def calls(event):
        p = event['payload']
        if event.get('type') == 'response_item' and p.get('type') in ('function_call', 'custom_tool_call'):
            return [(p.get('call_id'), codex_tool(p) or 'unknown')]
        return []

    @staticmethod
    def usage(event, row):
        p = event['payload']
        if event.get('type') != 'token_usage_record' or p.get('thread_id') != row['native_id']:
            return None
        usage = p.get('usage')
        raw = ('input_tokens', 'cached_input_tokens', 'cache_write_input_tokens', 'output_tokens',
               'reasoning_output_tokens', 'total_tokens')
        if not p.get('response_id') or not isinstance(usage, dict) or any(count(usage.get(k)) is None for k in raw):
            return INVALID
        # Codex counts cached input inside input_tokens; the common model keeps them apart.
        return p['response_id'], {
            'input_tokens': max(usage['input_tokens'] - usage['cached_input_tokens'], 0),
            'cache_read_input_tokens': usage['cached_input_tokens'],
            'cache_write_input_tokens': usage['cache_write_input_tokens'],
            'output_tokens': usage['output_tokens'],
            'reasoning_output_tokens': usage['reasoning_output_tokens']}, {k: usage[k] for k in raw}


def codex_parent(meta):
    direct = meta.get('parent_thread_id') or meta.get('forked_from_id')
    source = meta.get('source')
    subagent = source.get('subagent') if isinstance(source, dict) else None
    spawn = subagent.get('thread_spawn') if isinstance(subagent, dict) else None
    return direct or (spawn.get('parent_thread_id') if isinstance(spawn, dict) else None)


def codex_tool(payload):
    return '.'.join(filter(None, [payload.get('namespace'), payload.get('name')]))


class Claude:
    name = 'claude'
    spawn_tools = {'Agent', 'Task'}
    conflict = 'max'  # one message is split over several records whose usage grows until the last one
    rewrite_hint = (' Claude Code appends to its transcripts, so a changed prefix means the file was edited,'
                    ' replaced or restored.')

    @staticmethod
    def replay_from(path, start):
        return None

    def repeats(self, path, start, end):
        """Offsets in [start, end) of records Claude Code wrote again: a record UUID already in the file, or an
        assistant record whose every text and tool_use block that message already had."""
        uuids, blocks, out = set(), set(), []
        for offset, _, event in read(path, 0, end, self.check):
            message = event.get('message') if isinstance(event.get('message'), dict) else {}
            keys = []
            if event.get('type') == 'assistant' and message.get('id') and isinstance(message.get('content'), list):
                keys = [(message['id'], b.get('id') or b.get('text')) for b in message['content']
                        if isinstance(b, dict) and b.get('type') in ('text', 'tool_use')]
            again = event.get('uuid') in uuids or bool(keys) and all(k in blocks for k in keys)
            if again and offset >= start:
                out.append(offset)
            if event.get('uuid'):
                uuids.add(event['uuid'])
            blocks.update(keys)
        return out

    @staticmethod
    def roots():
        return [Path(os.environ.get('CLAUDE_CONFIG_DIR', Path.home() / '.claude')) / 'projects']

    @staticmethod
    def check(value):
        if not isinstance(value.get('type'), str):
            raise ValueError('Expected a typed transcript record')

    def candidates(self, root, project):
        if (root / 'projects').is_dir():
            return [], [f'{root} looks like a Claude Code configuration directory; its transcripts are under {root / "projects"}']
        if any(root.glob('*.jsonl')):
            folders = [root]  # one project folder given directly
        else:
            # Folder names are the launch directory with every other character turned into '-': lossy, so
            # only a prefilter; the recorded cwd decides. Long names are cut, hence the 80-character prefix.
            slug = re.sub(r'[^A-Za-z0-9]', '-', str(project))[:80]
            folders = [d for d in root.iterdir() if d.is_dir() and d.name.startswith(slug)]
        return sorted(p for folder in folders for p in folder.rglob('*.jsonl')), []

    def metadata(self, path):
        subagent = path.parent.name == 'subagents'
        first_session = cwd = created = agent_id = None
        for _, _, record in read(path, check=self.check):
            created = created or record.get('timestamp')
            first_session = first_session or record.get('sessionId')
            agent_id = agent_id or record.get('agentId')
            if record.get('cwd'):
                cwd = record['cwd']
                break
        if not cwd or not (first_session or subagent):
            raise ValueError('No complete Claude Code record with cwd yet: ' + str(path))
        if subagent:
            try:
                info = json.loads(path.with_suffix('.meta.json').read_text())
            except (OSError, ValueError):
                info = {}
            owner = path.parent.parent.name
            agent_id = agent_id or path.stem.removeprefix('agent-')
            # A fork gets copies of its parent's subagent transcripts; they keep the parent's sessionId.
            own = first_session in (None, owner, agent_id)
            return {'id': agent_id if own else f'{agent_id}@{owner}', 'cwd': [cwd],
                    'parent': owner, 'subagent': True, 'created': created,
                    'agent': info.get('agentType') if isinstance(info, dict) else None}
        # A fork starts with the parent's records, which keep the parent's sessionId; look a little past a
        # first record of its own in case the fork writes one before the copies.
        parent = None
        for n, (_, _, record) in enumerate(read(path, check=self.check)):
            if n >= 20:
                break
            if record.get('sessionId') not in (None, path.stem):
                parent = record['sessionId']
                break
        return {'id': path.stem, 'cwd': [cwd], 'parent': parent,
                'subagent': False, 'created': created, 'agent': None}

    @staticmethod
    def timestamp(event):
        return event.get('timestamp')

    @staticmethod
    def context():
        return None

    @staticmethod
    def inherited(event, row):
        if event.get('isCompactSummary'):
            return True
        if row.get('subagent'):
            agent_id, _, copy = row['native_id'].partition('@')
            if event.get('agentId') not in (None, agent_id):
                return True
            # An original belongs to its agent whatever sessionId it carries; a fork's copy keeps the parent's.
            return bool(copy) and event.get('sessionId') not in (None, copy)
        return event.get('sessionId') not in (None, row['native_id'])

    def items(self, event, row, ctx):
        kind = event.get('type')
        message = event.get('message') if isinstance(event.get('message'), dict) else {}
        content = message.get('content')
        base = {'kind': kind}
        out = []
        if kind == 'user' and not event.get('isMeta'):
            if event.get('isCompactSummary'):
                return [{**base, 'type': 'compact_summary', 'event': 'context', 'role': 'user', 'text': text_of(content)}]
            if isinstance(content, str):
                return [{**base, 'type': 'message', 'event': 'message', 'role': 'user', 'text': content}]
            blocks = [b for b in content or [] if isinstance(b, dict)]
            text = [b['text'] for b in blocks if b.get('type') == 'text' and isinstance(b.get('text'), str)]
            if text:
                out.append({**base, 'type': 'message', 'event': 'message', 'role': 'user', 'text': '\n'.join(text)})
            for b in blocks:
                if b.get('type') == 'tool_result':
                    out.append({**base, 'type': 'tool_result', 'event': 'tool_output', 'call_id': b.get('tool_use_id'),
                                'error': bool(b.get('is_error')), 'text': text_of(b.get('content'))})
        elif kind == 'assistant':
            model = message.get('model')
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict):
                    continue
                if b.get('type') == 'text' and isinstance(b.get('text'), str):
                    out.append({**base, 'type': 'message', 'event': 'message', 'role': 'assistant', 'model': model,
                                'text': b['text']})
                elif b.get('type') == 'tool_use':
                    out.append({**base, 'type': 'tool_use', 'event': 'tool_call', 'tool': b.get('name'),
                                'call_id': b.get('id'), 'model': model,
                                'text': json.dumps(b.get('input'), ensure_ascii=False)})
                # thinking and redacted_thinking blocks are hidden reasoning and are never emitted
        elif kind == 'system' and event.get('subtype') in ('compact_boundary', 'api_error'):
            out.append({**base, 'type': event['subtype'],
                        'event': 'context' if event['subtype'] == 'compact_boundary' else 'turn',
                        'text': text_of(event.get('content'))})
        # api-request copies, attachments (injected instructions), file history and bookkeeping are skipped
        return out

    @staticmethod
    def calls(event):
        message = event.get('message')
        if event.get('type') != 'assistant' or not isinstance(message, dict) or not isinstance(message.get('content'), list):
            return []
        return [(b.get('id'), b.get('name') or 'unknown') for b in message['content']
                if isinstance(b, dict) and b.get('type') == 'tool_use']

    @staticmethod
    def usage(event, row):
        message = event.get('message')
        if event.get('type') != 'assistant' or not isinstance(message, dict) or 'usage' not in message:
            return None
        usage = message['usage']
        if not message.get('id') or not isinstance(usage, dict) or count(usage.get('input_tokens')) is None \
                or count(usage.get('output_tokens')) is None:
            return INVALID
        details = usage.get('output_tokens_details')
        normalised = {'input_tokens': usage['input_tokens'],
                      'cache_read_input_tokens': count(usage.get('cache_read_input_tokens')),
                      'cache_write_input_tokens': count(usage.get('cache_creation_input_tokens')),
                      'output_tokens': usage['output_tokens'],
                      'reasoning_output_tokens': count(details.get('thinking_tokens')) if isinstance(details, dict) else None}
        return message['id'], normalised, normalised


class Agy:
    name = 'agy'
    spawn_tools = {'invoke_subagent'}
    conflict = 'first'
    rewrite_hint = (' agy rewrites a conversation when it is compacted (agy conversations compact);'
                    ' do not compact conversations before they are reviewed.')
    transcript = Path('.system_generated/logs/transcript_full.jsonl')

    @staticmethod
    def replay_from(path, start):
        """Tool results carry no call id and pair with the calls of the latest planner step, so a page replays
        from that step: found by reading backwards, not by parsing the whole prefix again."""
        for offset, line in lines_before(path, start):
            if b'PLANNER_RESPONSE' not in line:
                continue
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict) and value.get('type') == 'PLANNER_RESPONSE':
                return offset
        return 0

    @staticmethod
    def repeats(path, start, end):
        return []

    def __init__(self):
        self.known = {}

    @staticmethod
    def roots():
        return [Path.home() / '.gemini' / 'antigravity-cli']

    @staticmethod
    def check(value):
        if not isinstance(value.get('type'), str) or type(value.get('step_index')) is not int:
            raise ValueError('Expected an agy step with type and step_index')

    @staticmethod
    def summaries(root):
        """Conversation workspace, parent and agent name from agy's summary database, opened read only."""
        db = root / 'conversation_summaries.db'
        if not db.is_file():
            raise FileNotFoundError(str(db))
        rows, problem = None, None
        for mode in ('ro', 'ro&immutable=1'):
            try:
                with closing(sqlite3.connect(f'{db.as_uri()}?mode={mode}', uri=True)) as connection:
                    rows = connection.execute(
                        'SELECT conversation_id, workspace_uris, parent_conversation_id, nesting_depth, agent_name'
                        ' FROM conversation_summaries').fetchall()
                break
            except sqlite3.Error as error:
                problem = error
        if rows is None:
            raise ValueError(f'Unreadable agy conversation summaries {db}: {problem}')
        result = {}
        for cid, uris, parent, depth, agent in rows:
            try:
                values = json.loads(uris or '[]')
            except ValueError:
                values = []
            workspaces = [unquote(urlparse(u).path) for u in values if isinstance(u, str) and u.startswith('file:')]
            result[cid] = {'id': cid, 'cwd': workspaces, 'parent': parent or None,
                           'subagent': bool(parent) or bool(depth), 'agent': agent or None}
        return result

    def candidates(self, root, project):
        try:
            rows = self.summaries(root)
        except FileNotFoundError:
            return [], [f'agy conversation summaries not found under {root}; its conversations cannot be matched to a project']
        paths, warnings = [], []
        for cid, meta in sorted(rows.items()):
            if not any(belongs(w, project) for w in meta['cwd']):
                continue
            path = root / 'brain' / cid / self.transcript
            self.known[str(path)] = meta
            if path.is_file():
                paths.append(path)
            else:
                warnings.append(f'agy conversation without a transcript: {cid}')
        brain = root / 'brain'
        for folder in sorted(brain.iterdir()) if brain.is_dir() else []:
            if folder.name not in rows and (folder / self.transcript).is_file():
                warnings.append(f'agy transcript without a summary row (workspace unknown): {folder.name}')
        return paths, warnings

    def metadata(self, path):
        meta = self.known.get(str(path))
        if meta is None:
            # <root>/brain/<id>/.system_generated/logs/transcript_full.jsonl
            meta = self.summaries(path.parents[4]).get(path.parents[2].name)
            if meta is None:
                raise ValueError('agy conversation has no summary row: ' + str(path))
        first = next(read(path, check=self.check), None)
        if not first:
            raise ValueError('No complete agy step yet: ' + str(path))
        return {**meta, 'created': first[2].get('created_at')}

    @staticmethod
    def timestamp(event):
        return event.get('created_at')

    @staticmethod
    def context():
        return {'pending': deque()}

    @staticmethod
    def inherited(event, row):
        return event['type'] in ('CHECKPOINT', 'CONVERSATION_HISTORY')

    @staticmethod
    def tool_calls(event):
        calls = event.get('tool_calls')
        if isinstance(calls, str):
            try:
                calls = json.loads(calls)
            except ValueError:
                calls = []
        return [c for c in calls if isinstance(c, dict)] if isinstance(calls, list) else []

    def items(self, event, row, ctx):
        kind, step = event['type'], event['step_index']
        base = {'kind': kind, 'type': kind.lower(), 'step': step}
        if kind == 'USER_INPUT':
            return [{**base, 'event': 'message', 'role': 'user', 'text': text_of(event.get('content'))}]
        if kind == 'PLANNER_RESPONSE':
            out = []
            # Results follow their planner step; an unanswered call must not shift later pairings.
            ctx['pending'].clear()
            if event.get('content'):
                out.append({**base, 'event': 'message', 'role': 'assistant', 'model': event.get('model'),
                            'text': text_of(event['content'])})
            for n, call in enumerate(self.tool_calls(event)):
                call_id = f'step{step}.{n}'
                ctx['pending'].append(call_id)
                out.append({**base, 'event': 'tool_call', 'tool': call.get('name'), 'call_id': call_id,
                            'model': event.get('model'), 'text': json.dumps(call.get('args'), ensure_ascii=False)})
            return out  # the thinking field is hidden reasoning and is never emitted
        if kind == 'CHECKPOINT':
            return [{**base, 'event': 'context', 'text': text_of(event.get('content'))}]
        if event.get('source') == 'MODEL':
            text = text_of(event.get('content'))
            item = {**base, 'event': 'tool_output', 'paired_by': 'order',
                    'call_id': ctx['pending'].popleft() if ctx['pending'] else None}
            if event.get('status') == 'ERROR':
                item['error'] = True
                text = (text + '\n' + text_of(event.get('error'))).strip()
            return [{**item, 'text': text}]
        return []  # SYSTEM_MESSAGE and CONVERSATION_HISTORY are instructions and copied context

    def calls(self, event):
        if event['type'] != 'PLANNER_RESPONSE':
            return []
        return [(f"step{event['step_index']}.{n}", c.get('name') or 'unknown') for n, c in enumerate(self.tool_calls(event))]

    @staticmethod
    def usage(event, row):
        if event['type'] != 'PLANNER_RESPONSE' or not any(k in event for k in ('input_tokens', 'output_tokens')):
            return None
        if count(event.get('input_tokens')) is None or count(event.get('output_tokens')) is None:
            return INVALID
        normalised = {'input_tokens': event['input_tokens'],
                      'cache_read_input_tokens': count(event.get('cache_read_tokens')),
                      'cache_write_input_tokens': None, 'output_tokens': event['output_tokens'],
                      'reasoning_output_tokens': None}
        return event['step_index'], normalised, normalised


def adapter(name):
    return {'codex': Codex, 'claude': Claude, 'agy': Agy}[name]()


def default_roots(names):
    return [(name, root) for name in names for root in adapter(name).roots()]
