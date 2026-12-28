import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import providers  # noqa: E402
import reflect  # noqa: E402
import report  # noqa: E402
import session_digest  # noqa: E402

USAGE = {'input_tokens': 7, 'cache_creation_input_tokens': 100, 'cache_read_input_tokens': 900,
         'output_tokens': 50, 'output_tokens_details': {'thinking_tokens': 10}}


def write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as f:
        for record in records:
            f.write(json.dumps(record) + '\n')


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root / 'my project'
        self.project.mkdir()
        self.state = self.root / 'state'
        self.claude = self.root / 'claude-projects'
        self.agy = self.root / 'agy'
        self.codex = self.root / 'codex'
        self.codex.mkdir()

    # Claude Code fixtures -------------------------------------------------------------------------
    def claude_record(self, kind, session='main-session', **fields):
        return {'type': kind, 'sessionId': session, 'cwd': str(self.project), 'timestamp': '2026-12-01T10:00:00Z', **fields}

    def claude_main(self):
        folder = self.claude / re.sub(r'[^A-Za-z0-9]', '-', str(self.project))  # Claude Code's folder naming
        path = folder / 'main-session.jsonl'
        write(path, [
            {'type': 'queue-operation', 'operation': 'enqueue', 'sessionId': 'main-session', 'timestamp': '2026-12-01T10:00:00Z'},
            self.claude_record('user', message={'role': 'user', 'content': 'Review the parser'}),
            self.claude_record('attachment', attachment={'type': 'system-reminder', 'content': 'injected instructions'}),
            self.claude_record('assistant', message={'id': 'msg1', 'model': 'claude-test', 'role': 'assistant', 'usage': USAGE,
                                                     'content': [{'type': 'thinking', 'thinking': 'hidden chain'}]}),
            self.claude_record('assistant', message={'id': 'msg1', 'model': 'claude-test', 'role': 'assistant', 'usage': USAGE,
                                                     'content': [{'type': 'text', 'text': 'Delegating the search.'}]}),
            self.claude_record('assistant', message={'id': 'msg1', 'model': 'claude-test', 'role': 'assistant', 'usage': USAGE,
                                                     'content': [{'type': 'tool_use', 'id': 'tool1', 'name': 'Agent', 'input': {'prompt': 'find it'}}]}),
            self.claude_record('api-request-blob', message={'content': [{'type': 'tool_result', 'tool_use_id': 'tool1', 'content': 'copy'}]}),
            self.claude_record('user', message={'role': 'user', 'content': [
                {'type': 'tool_result', 'tool_use_id': 'tool1', 'content': [{'type': 'text', 'text': 'found it'}], 'is_error': False}]}),
            self.claude_record('system', subtype='compact_boundary', content='Conversation compacted'),
            self.claude_record('user', isCompactSummary=True, message={'role': 'user', 'content': 'Summary of earlier work'}),
            self.claude_record('user', isMeta=True, message={'role': 'user', 'content': 'local command caveat'}),
        ])
        subagent = folder / 'main-session' / 'subagents' / 'agent-a1.jsonl'
        write(subagent, [
            self.claude_record('user', agentId='a1', isSidechain=True, message={'role': 'user', 'content': 'find it'}),
            self.claude_record('assistant', agentId='a1', message={'id': 'msg9', 'model': 'claude-small', 'usage': USAGE,
                                                                   'content': [{'type': 'tool_use', 'id': 'tool9', 'name': 'Grep', 'input': {}}]}),
        ])
        subagent.with_suffix('.meta.json').write_text(json.dumps({'agentType': 'Explore', 'toolUseId': 'tool1'}))
        fork = folder / 'fork-session.jsonl'
        write(fork, [
            self.claude_record('assistant', message={'id': 'msg1', 'usage': USAGE,
                                                     'content': [{'type': 'tool_use', 'id': 'tool1', 'name': 'Agent', 'input': {}}]}),
            {'type': 'derived-from', 'sessionId': 'fork-session', 'sessions': [{'id': 'main-session', 'via': 'fork'}]},
            self.claude_record('user', session='fork-session', message={'role': 'user', 'content': 'Try another way'}),
        ])
        copy = folder / 'fork-session' / 'subagents' / 'agent-a1.jsonl'  # Claude copies subagents into a fork
        write(copy, [json.loads(line) for line in subagent.read_text().splitlines()])
        other = self.claude / '-elsewhere' / 'other.jsonl'
        write(other, [{'type': 'user', 'sessionId': 'other', 'cwd': '/elsewhere', 'message': {'content': 'x'}}])
        return path

    def test_claude_sessions_subagents_and_forks_are_found_by_cwd(self):
        self.claude_main()
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        rows = {r['session']: r for r in batch['ranges']}
        self.assertEqual(set(rows), {'claude:main-session', 'claude:a1', 'claude:fork-session', 'claude:a1@fork-session'})
        self.assertEqual(rows['claude:a1@fork-session']['parent'], 'claude:fork-session')
        self.assertEqual(rows['claude:a1']['parent'], 'claude:main-session')
        self.assertTrue(rows['claude:a1']['subagent'])
        self.assertEqual(rows['claude:a1']['agent'], 'Explore')
        self.assertEqual(rows['claude:fork-session']['parent'], 'claude:main-session')
        self.assertFalse(rows['claude:fork-session']['subagent'])
        self.assertEqual(batch['providers'], ['claude'])

    def test_claude_evidence_skips_noise_and_marks_context(self):
        self.claude_main()
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        value = reflect.evidence(Path(batch['batch']), 'claude:main-session')
        text = json.dumps(value)
        for hidden in ('hidden chain', 'injected instructions', 'copy', 'local command caveat'):
            self.assertNotIn(hidden, text)
        events = [(x['event'], x.get('role'), x.get('tool'), x.get('call_id')) for x in value['items']]
        self.assertIn(('tool_call', None, 'Agent', 'tool1'), events)
        self.assertIn(('tool_output', None, None, 'tool1'), events)
        self.assertEqual([x['event'] for x in value['items']][:2], ['message', 'message'])
        summary = next(x for x in value['items'] if x['type'] == 'compact_summary')
        self.assertTrue(summary['inherited_context'])
        fork = reflect.evidence(Path(batch['batch']), 'fork-session')
        self.assertEqual([x['inherited_context'] for x in fork['items']], [True, False])

    def test_claude_metrics_count_usage_once_and_skip_copied_history(self):
        self.claude_main()
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        claude = report.metrics(batch)['providers']['claude']
        main, child = claude['main'], claude['subagents']
        self.assertEqual(main['sessions'], 2)
        self.assertEqual(main['tool_calls'], 1)  # the fork's copied Agent call is not charged again
        self.assertEqual(main['usage_records'], 1)
        self.assertEqual(main['tokens'], {'input_tokens': 7, 'cache_read_input_tokens': 900, 'cache_write_input_tokens': 100,
                                          'output_tokens': 50, 'reasoning_output_tokens': 10})
        self.assertEqual(child['tools'], {'Grep': 1})  # the fork's copy of the subagent is not charged again
        self.assertEqual(child['sessions'], 2)
        self.assertEqual(claude['subagent_starts'], 1)

    def test_claude_split_message_counts_its_final_usage_once(self):
        path = self.claude_main()
        grow = lambda out: self.claude_record('assistant', message={
            'id': 'msg2', 'usage': {**USAGE, 'output_tokens': out, 'output_tokens_details': {'thinking_tokens': 4}},
            'content': [{'type': 'text', 'text': 'part'}]})
        write(path, [grow(3), grow(3), grow(240), grow(0)])  # partial, partial, final, zeroed copy
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        main = report.metrics(batch)['providers']['claude']['main']
        self.assertEqual(main['usage_records'], 2)
        self.assertEqual(main['tokens']['output_tokens'], 50 + 240)
        self.assertEqual(main['ignored_usage_records'], 0)

    def test_claude_records_written_again_appear_once_in_evidence(self):
        path = self.claude_main()
        again = self.claude_record('assistant', uuid='u5', message={
            'id': 'msg5', 'usage': USAGE, 'content': [{'type': 'tool_use', 'id': 'tool5', 'name': 'Read', 'input': {}}]})
        part = lambda out: self.claude_record('assistant', message={
            'id': 'msg6', 'usage': {**USAGE, 'output_tokens': out}, 'content': [{'type': 'text', 'text': 'part'}]})
        write(path, [again, part(3), part(9), self.claude_record('user', message={'role': 'user', 'content': 'next'}), again])
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        row = next(r for r in batch['ranges'] if r['session'] == 'claude:main-session')
        self.assertEqual(len(row['repeats']), 2)
        value = reflect.evidence(Path(batch['batch']), 'claude:main-session', limit=500)
        calls = [x['call_id'] for x in value['items'] if x['event'] == 'tool_call']
        self.assertEqual(calls.count('tool5'), 1)
        self.assertEqual([x['text'] for x in value['items']].count('part'), 1)
        # A page that starts after the first copy still leaves the later one out.
        later = reflect.evidence(Path(batch['batch']), 'claude:main-session', offset=row['repeats'][-1])
        self.assertEqual(later['items'], [])
        self.assertTrue(later['done'])

    def test_evidence_limit_ends_pages_at_record_boundaries(self):
        path = self.claude_main()
        many = self.claude_record('assistant', message={'id': 'msg7', 'usage': USAGE, 'content': [
            {'type': 'tool_use', 'id': f'call{n}', 'name': 'Read', 'input': {}} for n in range(3)]})
        write(path, [many])
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        rows = {r['session']: r for r in batch['ranges']}
        first = reflect.evidence(Path(batch['batch']), 'claude:main-session', limit=2)
        self.assertEqual(len(first['items']), 2)
        pages, offset, seen = 0, None, []
        while True:  # one record with three calls and a limit of two: the page holds the whole record alone
            page = reflect.evidence(Path(batch['batch']), 'claude:main-session', offset=offset, limit=2)
            self.assertTrue(len(page['items']) <= 2 or len({x['offset'] for x in page['items']}) == 1)
            seen += page['items']
            pages, offset = pages + 1, page['next_offset']
            if page['done']:
                break
        self.assertEqual([x['call_id'] for x in seen if x['event'] == 'tool_call'][-3:], ['call0', 'call1', 'call2'])
        whole = reflect.evidence(Path(batch['batch']), 'claude:main-session', limit=500)
        self.assertEqual([x['offset'] for x in seen], [x['offset'] for x in whole['items']])

    def test_claude_subagent_with_its_own_session_id_is_not_copied_context(self):
        self.claude_main()
        folder = self.claude / re.sub(r'[^A-Za-z0-9]', '-', str(self.project))
        write(folder / 'main-session' / 'subagents' / 'agent-b2.jsonl', [
            self.claude_record('user', session='b2', agentId='b2', message={'role': 'user', 'content': 'check it'})])
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        rows = {r['session']: r for r in batch['ranges']}
        self.assertEqual(rows['claude:b2']['parent'], 'claude:main-session')
        value = reflect.evidence(Path(batch['batch']), 'claude:b2')
        self.assertEqual([x['inherited_context'] for x in value['items']], [False])

    def test_backward_line_reader_matches_a_forward_read(self):
        from providers import lines_before, read
        path = self.root / 'lines.jsonl'
        write(path, [{'type': 'x' * n, 'n': n} for n in range(40)])
        forward = [(o, json.dumps(v).encode()) for o, _, v in read(path)]
        end = forward[25][0]
        for chunk in (7, 64, 1 << 16):
            self.assertEqual(list(lines_before(path, end, chunk)), forward[:25][::-1])

    def test_claude_configuration_directory_is_named_as_the_wrong_root(self):
        (self.claude / 'projects').mkdir(parents=True)
        (self.claude / 'history.jsonl').write_text('{"display": "prompt"}\n')  # real configuration folders have one
        batch = reflect.prepare(self.project, [('claude', self.claude)], self.state)
        self.assertTrue(any('configuration directory' in w for w in batch['warnings']))

    # agy fixtures ---------------------------------------------------------------------------------
    def agy_setup(self):
        db = self.agy / 'conversation_summaries.db'
        db.parent.mkdir(parents=True)
        with sqlite3.connect(db) as connection:
            connection.execute('CREATE TABLE conversation_summaries (conversation_id text, workspace_uris text, '
                               'parent_conversation_id text, nesting_depth integer, agent_name text)')
            uri = json.dumps([self.project.as_uri()])
            connection.executemany('INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?)', [
                ('c1', uri, '', 0, ''), ('c2', uri, 'c1', 1, 'helper'),
                ('c3', json.dumps([Path('/elsewhere').as_uri()]), '', 0, ''), ('c4', uri, '', 0, '')])
        connection.close()
        steps = [
            {'step_index': 0, 'source': 'SYSTEM', 'type': 'SYSTEM_MESSAGE', 'created_at': '2026-12-01T10:00:00Z', 'content': 'system rules'},
            {'step_index': 1, 'source': 'USER_EXPLICIT', 'type': 'USER_INPUT', 'created_at': '2026-12-01T10:00:00Z', 'content': 'Animate it'},
            {'step_index': 2, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE', 'created_at': '2026-12-01T10:00:01Z', 'model': 'gemini-test',
             'input_tokens': 20, 'cache_read_tokens': 300, 'output_tokens': 40, 'thinking': 'secret plan',
             'tool_calls': [{'name': 'read_file', 'args': {'Path': '/a'}}, {'name': 'run_command', 'args': {'CommandLine': 'make'}}]},
            {'step_index': 3, 'source': 'MODEL', 'type': 'VIEW_FILE', 'status': 'DONE', 'created_at': '2026-12-01T10:00:02Z', 'content': 'file body'},
            {'step_index': 4, 'source': 'MODEL', 'type': 'RUN_COMMAND', 'status': 'ERROR', 'created_at': '2026-12-01T10:00:03Z', 'content': 'exit 1', 'error': 'make failed'},
            {'step_index': 5, 'source': 'SYSTEM', 'type': 'CHECKPOINT', 'created_at': '2026-12-01T10:00:04Z', 'content': 'earlier work summary'},
            {'step_index': 6, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE', 'created_at': '2026-12-01T10:00:05Z', 'model': 'gemini-test',
             'input_tokens': 5, 'cache_read_tokens': 0, 'output_tokens': 9, 'content': 'Done.'},
        ]
        path = self.agy / 'brain' / 'c1' / '.system_generated' / 'logs' / 'transcript_full.jsonl'
        write(path, steps)
        write(self.agy / 'brain' / 'c2' / '.system_generated' / 'logs' / 'transcript_full.jsonl', [
            {'step_index': 0, 'source': 'USER_EXPLICIT', 'type': 'USER_INPUT', 'created_at': '2026-12-01T10:01:00Z', 'content': 'sub task'},
            {'step_index': 1, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE', 'created_at': '2026-12-01T10:01:01Z',
             'input_tokens': 1, 'output_tokens': 2, 'tool_calls': [{'name': 'invoke_subagent', 'args': {}}]}])
        write(self.agy / 'brain' / 'c5' / '.system_generated' / 'logs' / 'transcript_full.jsonl', [
            {'step_index': 0, 'source': 'USER_EXPLICIT', 'type': 'USER_INPUT', 'created_at': '2026-12-01T10:00:00Z', 'content': 'orphan'}])
        return path

    def test_agy_sessions_come_from_summaries_with_coverage_warnings(self):
        self.agy_setup()
        batch = reflect.prepare(self.project, [('agy', self.agy)], self.state)
        rows = {r['session']: r for r in batch['ranges']}
        self.assertEqual(set(rows), {'agy:c1', 'agy:c2'})
        self.assertEqual((rows['agy:c2']['parent'], rows['agy:c2']['subagent'], rows['agy:c2']['agent']), ('agy:c1', True, 'helper'))
        self.assertIn('agy conversation without a transcript: c4', batch['warnings'])
        self.assertIn('agy transcript without a summary row (workspace unknown): c5', batch['warnings'])

    def test_agy_evidence_pairs_results_by_order_across_pages(self):
        self.agy_setup()
        batch = reflect.prepare(self.project, [('agy', self.agy)], self.state)
        value = reflect.evidence(Path(batch['batch']), 'agy:c1')
        text = json.dumps(value)
        self.assertNotIn('secret plan', text)
        self.assertNotIn('system rules', text)
        outputs = [x for x in value['items'] if x['event'] == 'tool_output']
        self.assertEqual([x['call_id'] for x in outputs], ['step2.0', 'step2.1'])
        self.assertTrue(outputs[1]['error'])
        self.assertIn('make failed', outputs[1]['text'])
        self.assertTrue(next(x for x in value['items'] if x['event'] == 'context')['inherited_context'])
        page = reflect.evidence(Path(batch['batch']), 'agy:c1', offset=outputs[1]['offset'], limit=1)
        self.assertEqual(page['items'][0]['call_id'], 'step2.1')

    def test_agy_unanswered_call_does_not_shift_later_pairs(self):
        path = self.agy_setup()
        write(path, [
            {'step_index': 7, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE', 'created_at': '2026-12-01T10:00:06Z',
             'tool_calls': [{'name': 'write_to_file', 'args': {}}]},
            {'step_index': 8, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE', 'created_at': '2026-12-01T10:00:07Z',
             'tool_calls': [{'name': 'list_dir', 'args': {}}]},
            {'step_index': 9, 'source': 'MODEL', 'type': 'LIST_DIRECTORY', 'created_at': '2026-12-01T10:00:08Z', 'content': 'a b'}])
        batch = reflect.prepare(self.project, [('agy', self.agy)], self.state)
        value = reflect.evidence(Path(batch['batch']), 'agy:c1')
        self.assertEqual(value['items'][-1]['call_id'], 'step8.0')

    def test_evidence_items_share_one_shape_and_bare_ids_must_be_unique(self):
        self.codex_session('main-session')
        self.claude_main()
        self.agy_setup()
        roots = [('codex', self.codex), ('claude', self.claude), ('agy', self.agy)]
        batch = reflect.prepare(self.project, roots, self.state)
        for row in batch['ranges']:
            for item in reflect.evidence(Path(batch['batch']), row['session'])['items']:
                self.assertTrue(set(reflect.SHAPE) <= set(item), (row['session'], item))
        with self.assertRaisesRegex(ValueError, 'several providers'):
            reflect.evidence(Path(batch['batch']), 'main-session')
        self.assertEqual(report.coverage(batch)['providers'], ['codex', 'claude', 'agy'])

    def test_agy_metrics_keep_unknown_token_fields_empty(self):
        self.agy_setup()
        batch = reflect.prepare(self.project, [('agy', self.agy)], self.state)
        agy = report.metrics(batch)['providers']['agy']
        self.assertEqual(agy['main']['tokens'], {'input_tokens': 25, 'cache_read_input_tokens': 300, 'cache_write_input_tokens': None,
                                                 'output_tokens': 49, 'reasoning_output_tokens': None})
        self.assertEqual(agy['main']['tools'], {'read_file': 1, 'run_command': 1})
        self.assertEqual(agy['subagent_starts'], 1)

    def test_rewritten_agy_prefix_stops_with_a_compaction_hint(self):
        path = self.agy_setup()
        batch = reflect.prepare(self.project, [('agy', self.agy)], self.state)
        report_path = self.root / 'report.md'
        report_path.write_text('| a | b |\n|---|---|\n| c | d |\n')
        reflect.finish(self.state, Path(batch['batch']), report_path)
        path.write_text(path.read_text().replace('Animate it', 'Compacted'))
        with self.assertRaisesRegex(ValueError, 'agy conversations compact'):
            reflect.prepare(self.project, [('agy', self.agy)], self.state)

    # Cross-provider behaviour ---------------------------------------------------------------------
    def codex_session(self, sid='s1'):
        write(self.codex / (sid + '.jsonl'), [
            {'type': 'session_meta', 'payload': {'id': sid, 'cwd': str(self.project), 'timestamp': '2026-11-01T00:00:00Z'}},
            {'type': 'response_item', 'timestamp': '2026-11-01T00:00:01Z', 'payload': {'type': 'message', 'role': 'user', 'content': 'hi'}}])

    # Codex: compressed logs and copied history ----------------------------------------------------
    def codex_log(self, name, own=(), **meta):
        path = self.codex / name
        write(path, [{'type': 'session_meta', 'timestamp': '2026-12-01T10:00:00Z', 'payload': {
            'id': name.split('.')[0], 'cwd': str(self.project), 'timestamp': '2026-12-01T10:00:00Z', **meta}}, *own])
        return path

    @staticmethod
    def codex_call(ordinal, call_id):
        return {'type': 'response_item', 'timestamp': '2026-12-01T10:00:01Z', 'ordinal': ordinal,
                'payload': {'type': 'function_call', 'name': 'exec', 'call_id': call_id, 'arguments': '{}'}}

    @staticmethod
    def pack(path):
        subprocess.run(['zstd', '-q', '--rm', str(path)], check=True)
        return path.with_name(path.name + '.zst')

    @unittest.skipUnless(shutil.which('zstd'), 'needs the zstd command')
    def test_codex_checkpoint_survives_compression_and_resume(self):
        path = self.codex_log('s1.jsonl', [self.codex_call(1, 'a')])
        batch = reflect.prepare(self.project, [('codex', self.codex)], self.state)
        packed = self.pack(path)
        # Compressed between prepare and evidence: the recorded path still works.
        self.assertEqual(len(reflect.evidence(batch['batch'], 's1')['items']), 1)
        note = self.root / 'report.md'
        note.write_text('| finding |')
        reflect.finish(self.state, batch['batch'], note)
        again = reflect.prepare(self.project, [('codex', self.codex)], self.state)
        self.assertEqual((again['ranges'], again['warnings']), ([], []))
        self.assertEqual(again['inventory'][0]['status'], 'reviewed')
        subprocess.run(['zstd', '-dq', '--rm', str(packed)], check=True)
        write(path, [self.codex_call(2, 'b')])
        self.assertEqual([r['events'] for r in reflect.prepare(self.project, [('codex', self.codex)], self.state)['ranges']], [1])

    @unittest.skipUnless(shutil.which('zstd'), 'needs the zstd command')
    def test_codex_compressed_logs_are_reported_when_they_cannot_be_read(self):
        self.pack(self.codex_log('s1.jsonl'))
        self.codex_log('s2.jsonl')
        with mock.patch.object(providers, 'zstd_reader', return_value=None):
            batch = reflect.prepare(self.project, [('codex', self.codex)], self.state)
        self.assertEqual([r['session'] for r in batch['ranges']], ['codex:s2'])
        self.assertRegex(batch['warnings'][0], '^1 compressed Codex logs .* zstd command$')

    @unittest.skipUnless(shutil.which('zstd'), 'needs the zstd command')
    def test_damaged_compressed_log_is_an_error_not_a_short_log(self):
        packed = self.pack(self.codex_log('s1.jsonl', [self.codex_call(n, str(n)) for n in range(200)]))
        packed.write_bytes(packed.read_bytes()[:-20])
        with self.assertRaisesRegex(ValueError, 'Damaged compressed log'):
            providers.log_size(packed)

    @unittest.skipUnless(shutil.which('zstd'), 'needs the zstd command')
    def test_digest_finds_and_reads_a_compressed_archived_session(self):
        home = self.root / 'codex-home'
        self.codex = home / 'archived_sessions'
        packed = self.pack(self.codex_log('rollout-2026-12-01T10-00-00-abc.jsonl', [
            {'type': 'event_msg', 'timestamp': '2026-12-01T10:00:01Z', 'payload': {
                'type': 'item_completed', 'item': {'type': 'CommandExecution', 'command': 'npm test', 'exit_code': 1}}}]))
        with mock.patch.dict(os.environ, {'CODEX_HOME': str(home)}):
            for found in (session_digest.locate('codex', session_id='abc'), session_digest.locate('codex', cwd=str(self.project))):
                self.assertEqual(found, str(packed))
        digest = session_digest.Digest(session_digest.detect_provider(packed))
        session_digest.read_from(packed, digest)
        self.assertEqual((digest.provider, digest.signals()['failed']), ('codex', 1))

    def test_codex_copied_history_is_known_by_its_ordinal(self):
        # The copies of a forked subagent carry the child's start time, so the timestamp cannot tell them apart.
        self.codex_log('child.jsonl', [self.codex_call(1, 'old'), self.codex_call(2, 'new')],
                       parent_thread_id='main', subagent_history_start_ordinal=2)
        batch = reflect.prepare(self.project, [('codex', self.codex)], self.state)
        items = reflect.evidence(batch['batch'], 'child')['items']
        self.assertEqual([i['inherited_context'] for i in items], [True, False])
        self.assertEqual(report.metrics(batch)['providers']['codex']['subagents']['tool_calls'], 1)

    def test_one_batch_covers_all_providers_and_metrics_stay_separate(self):
        self.codex_session()
        self.claude_main()
        self.agy_setup()
        roots = [('codex', self.codex), ('claude', self.claude), ('agy', self.agy)]
        batch = reflect.prepare(self.project, roots, self.state)
        self.assertEqual(batch['providers'], ['codex', 'claude', 'agy'])
        self.assertEqual({k: v['with_new_content'] for k, v in batch['summary']['by_provider'].items()},
                         {'codex': 1, 'claude': 4, 'agy': 2})
        self.assertEqual(set(report.metrics(batch)['providers']), {'codex', 'claude', 'agy'})
        self.assertEqual({r['provider'] for r in report.coverage(batch)['ranges']}, {'codex', 'claude', 'agy'})

    def test_log_roots_parse_providers_and_narrowing(self):
        roots = reflect.log_roots(['claude=/c', '/plain', 'agy=/a'], ['claude', 'codex'])
        self.assertEqual(roots, [('claude', Path('/c')), ('codex', Path('/plain'))])
        self.assertEqual({name for name, _ in reflect.log_roots(None, ['agy'])}, {'agy'})

    def test_same_id_in_two_providers_needs_a_provider_prefix(self):
        self.codex_session('main-session')
        self.claude_main()
        roots = [('codex', self.codex), ('claude', self.claude)]
        with self.assertRaisesRegex(ValueError, 'several providers'):
            reflect.prepare(self.project, roots, self.state, session='main-session')
        batch = reflect.prepare(self.project, roots, self.state, session='codex:main-session')
        self.assertEqual([r['session'] for r in batch['ranges']], ['codex:main-session'])

    def test_version_1_state_keeps_codex_checkpoints_and_old_batches_are_refused(self):
        self.codex_session()
        log = self.codex / 's1.jsonl'
        self.state.mkdir()
        size = log.stat().st_size
        (self.state / 'state.json').write_text(json.dumps({
            'version': 1, 'project': str(self.project), 'reports': [],
            'sessions': {'s1': {'end': size, 'sha256': reflect.digest(log, size), 'path': str(log)}}}))
        batch = reflect.prepare(self.project, [self.codex], self.state)
        self.assertEqual(batch['ranges'], [])
        self.assertEqual(batch['summary']['already_reviewed'], 1)
        write(log, [{'type': 'response_item', 'timestamp': '2026-11-01T00:00:02Z', 'payload': {'type': 'message', 'role': 'user', 'content': 'more'}}])
        batch = reflect.prepare(self.project, [self.codex], self.state)
        self.assertEqual(batch['ranges'][0]['start'], size)
        old = dict(batch, version=1)
        old_path = self.state / 'old-batch.json'
        old_path.write_text(json.dumps(old))
        report_path = self.root / 'report.md'
        report_path.write_text('| a | b |\n|---|---|\n| c | d |\n')
        with self.assertRaisesRegex(ValueError, 'older helper version'):
            reflect.finish(self.state, old_path, report_path)
        reflect.finish(self.state, Path(batch['batch']), report_path)
        saved = json.loads((self.state / 'state.json').read_text())
        self.assertEqual((saved['version'], list(saved['sessions'])), (2, ['codex:s1']))


if __name__ == '__main__':
    unittest.main()
