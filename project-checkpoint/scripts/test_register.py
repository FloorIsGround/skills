"""Controlled local behavior tests. Only temporary vaults and synthetic sessions."""
import copy
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('register', Path(__file__).with_name('register.py'))
register = importlib.util.module_from_spec(spec)
spec.loader.exec_module(register)


def update(pid='demo', purpose='Synthetic project'):
    return {'project_id': pid, 'title': pid.title(), 'category': 'Exploratory', 'provisional': True,
            'purpose': purpose, 'works': ['Offline fixture works'], 'waiting': ['Runtime unverified'],
            'next_action': 'Assess fixture', 'tests': {'passed': 'fixture only', 'failed': 'none reported', 'not_run': 'live project'},
            'refs': ['[[Home]]'], 'aliases': ['example'] if pid == 'demo' else [],
            'evidence': [{'date': '2026-10-12', 'kind': 'historical report', 'ref': 'synthetic-session', 'summary': 'Synthetic offline milestone'}],
            'expected_sha256': None}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.vault = self.root / 'vault'
        self.db = self.root / 'state.db'
        self.config = {'vault': str(self.vault), 'session_db': str(self.db), 'initial_days': 7, 'overlap_hours': 48}
        self.r = register.Register(self.config)

    def tearDown(self):
        self.tmp.cleanup()

    def test_writes_preserve_personal_content_and_recover_without_duplicates(self):
        packet = {'updates': [update()]}
        self.r.apply(packet, dry_run=True)
        self.assertFalse(self.vault.exists())
        self.r.apply(packet)
        p = self.vault / 'Projects/demo.md'
        p.write_text(p.read_text() + 'A personal note to keep.\n')
        before = p.read_text()
        state_before = self.r.state_path.read_bytes()
        self.assertEqual(self.r.apply(packet)['writes'], 0)
        self.assertEqual(p.read_text(), before)
        self.assertEqual(self.r.state_path.read_bytes(), state_before)
        second = update(purpose='Meaningful second checkpoint')
        second['expected_sha256'] = register.digest(before)
        real_atomic = register.atomic
        failed = False

        def interrupted(path, content):
            nonlocal failed
            if path == self.r.state_path and not failed:
                failed = True
                raise OSError('synthetic interrupted final state write')
            return real_atomic(path, content)

        with patch.object(register, 'atomic', interrupted):
            with self.assertRaises(OSError):
                self.r.apply({'updates': [second]})
        self.assertEqual(self.r.state_path.read_bytes(), state_before)
        self.assertTrue((self.r.meta / 'pending.json').exists())
        self.r.recover()
        self.assertIn('A personal note to keep.', p.read_text())
        self.assertEqual(self.r.apply({'updates': [second]})['writes'], 0)
        self.assertEqual(self.r.verify()['checkpoint_events'], 2)
        # A user's edit inside the managed block must also survive and stop replacement.
        p.write_text(p.read_text().replace('Meaningful second checkpoint', 'User correction'))
        third = update(purpose='Third checkpoint')
        third['expected_sha256'] = register.digest(p.read_text())
        with self.assertRaisesRegex(AssertionError, 'user edited managed'):
            self.r.apply({'updates': [third]})
        self.assertIn('User correction', p.read_text())
        duplicate = update('different')
        duplicate['aliases'] = ['example']
        with self.assertRaisesRegex(AssertionError, 'duplicate umbrella'):
            self.r.apply({'updates': [duplicate]})
        # Existing unrelated user notes and occupied destinations are never replaced.
        custom = self.vault / 'Projects/personal.md'
        custom.write_text('# My personal project\nKeep this.\n')
        with self.assertRaisesRegex(AssertionError, 'read existing user'):
            self.r.apply({'updates': [update('another')]})
        self.assertEqual(custom.read_text(), '# My personal project\nKeep this.\n')

    def test_weekly_window_overlap_late_evidence_dedup_and_success_only_cursor(self):
        self.r.apply({'updates': [update()]})
        with sqlite3.connect(self.db) as c:
            c.executescript('CREATE TABLE sessions(id TEXT PRIMARY KEY,title TEXT,source TEXT); CREATE TABLE messages(id INTEGER PRIMARY KEY,session_id TEXT,role TEXT,content TEXT,timestamp REAL,message_uid TEXT,active INTEGER);')
            c.executemany('INSERT INTO sessions VALUES(?,?,?)', [('s', 'Demo', 'cli'), ('child', 'Compressed child', 'cli')])
            c.executemany('INSERT INTO messages VALUES(?,?,?,?,?,?,?)', [(1,'s','assistant','Fresh report',1000000,'a',1),(2,'child','assistant','Fresh report',1000001,'b',1),(3,'s','tool','PRIVATE TOOL DATA',1000002,'c',1),(4,'s','user','Old report',1,'d',1),(5,'s','assistant','Inactive',1000000,'e',0),(6,'s','system','PRIVATE SYSTEM',1000000,'f',1)])
        window = self.r.scan(now=1000010)
        self.assertEqual([m['id'] for m in window['messages']], [1])
        self.assertNotIn('Fresh report', json.dumps(window))
        self.assertEqual(list(self.r.show(window))[0]['content'], 'Fresh report')
        review = {'updates': [], 'review': {'summary': 'No new project evidence.', 'assessed_message_ids': [1]}}
        state_before = self.r.state_path.read_bytes()
        self.r.apply(review, window, dry_run=True)
        self.assertEqual(state_before, self.r.state_path.read_bytes())
        bad = copy.deepcopy(review)
        bad['review']['assessed_message_ids'] = []
        with self.assertRaisesRegex(AssertionError, 'coverage incomplete'):
            self.r.apply(bad, window)
        self.assertEqual(self.r.state()['last_review_success'], None)
        self.r.apply(review, window)
        self.assertEqual(self.r.state()['last_review_success'], 1000010)
        self.assertEqual(self.r.apply(review, window)['status'], 'already_applied')
        self.assertFalse(self.r.scan(now=1000020)['messages'])
        with sqlite3.connect(self.db) as c:
            c.executemany('INSERT INTO messages VALUES(?,?,?,?,?,?,?)', [(7,'s','assistant','Late historic message',2,'late',1),(8,'s','assistant','Fresh next checkpoint',1000030,'new',1),(9,'s','assistant','Future',2000000,'future',1)])
        next_window = self.r.scan(now=1000040)
        self.assertEqual([m['id'] for m in next_window['messages']], [7,8])
        self.assertLess(next_window['lower'], window['upper'])
        # Concurrent checkpoint invalidates a prepared review's state snapshot.
        new = update(purpose='Concurrent checkpoint')
        new['expected_sha256'] = register.digest((self.vault/'Projects/demo.md').read_text())
        self.r.apply({'updates':[new]})
        next_review = {'updates': [], 'review': {'summary':'Reviewed late history.', 'assessed_message_ids':[7,8]}}
        with self.assertRaisesRegex(AssertionError, 'stale state'):
            self.r.apply(next_review,next_window)
        self.assertEqual(self.r.state()['last_review_success'],1000010)

    def test_bounded_batches_do_not_skip_records_or_advance_on_write_failure(self):
        self.config['max_messages'] = 2
        self.r = register.Register(self.config)
        self.r.apply({'updates':[update()]})
        with sqlite3.connect(self.db) as c:
            c.executescript('CREATE TABLE sessions(id TEXT PRIMARY KEY,title TEXT,source TEXT); CREATE TABLE messages(id INTEGER PRIMARY KEY,session_id TEXT,role TEXT,content TEXT,timestamp REAL,message_uid TEXT,active INTEGER);')
            c.execute("INSERT INTO sessions VALUES('s','Demo','cli')")
            c.executemany('INSERT INTO messages VALUES(?,?,?,?,?,?,?)', [(i,'s','assistant','Report '+str(i),1000000+i,str(i),1) for i in range(1,8)])
        window = self.r.scan(now=1000020)
        self.assertEqual([m['id'] for m in window['messages']],[1,2])
        self.assertTrue(window['has_more'])
        review = {'updates':[], 'review':{'summary':'First bounded batch.', 'assessed_message_ids':[1,2]}}
        real_atomic = register.atomic
        def fail_final(path,content):
            if path == self.r.state_path:
                raise OSError('synthetic interruption')
            return real_atomic(path,content)
        with patch.object(register,'atomic',fail_final):
            with self.assertRaises(OSError):
                self.r.apply(review,window)
        self.assertIsNone(self.r.state()['last_review_success'])
        self.r.recover()
        self.assertEqual(self.r.state()['last_review_success'],1000002)
        seen=[1,2]
        for _ in range(4):
            w=self.r.scan(now=1000020)
            ids=[m['id'] for m in w['messages']]
            seen.extend(ids)
            self.r.apply({'updates':[], 'review':{'summary':'Next batch.', 'assessed_message_ids':ids}},w)
            if not w['has_more']:
                break
        self.assertEqual(seen,list(range(1,8)))
        self.assertEqual(self.r.state()['last_review_success'],1000020)
        self.assertFalse(self.r.scan(now=1000020)['messages'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
