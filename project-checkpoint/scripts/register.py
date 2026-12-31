#!/usr/bin/env python3
"""Private Markdown register: guarded writes and read-only Hermes review windows."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import tempfile
import time

START = '<!-- project-register:current:start -->'
END = '<!-- project-register:current:end -->'
CATEGORIES = ['Active', 'Parked', 'Exploratory', 'Working infrastructure', 'To revisit', 'Completed', 'Cancelled']
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / 'references' / 'config.json'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def timestamp(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat().replace('+00:00', 'Z')


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(prefix='.register-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
        assert path.read_text() == content, 'read-back failed'
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Register:
    def __init__(self, config):
        self.config = config
        self.vault = Path(config['vault']).expanduser().absolute()
        self.meta = self.vault / '.register'
        self.state_path = self.meta / 'state.json'

    def host_check(self):
        if self.config.get('hostname'):
            assert socket.gethostname() == self.config['hostname'], 'wrong host; refusing writes'
        if self.config.get('address'):
            addresses = subprocess.check_output(['ip', '-brief', 'address'], text=True)
            assert self.config['address'] + '/' in addresses, 'cannot verify configured host address; refusing writes'

    def path(self, relative):
        p = self.vault / relative
        assert not p.is_symlink(), 'symlink target rejected'
        assert p.resolve().is_relative_to(self.vault.resolve()), 'path escapes vault'
        return p

    def state(self):
        if not self.state_path.exists():
            return {'version': 1, 'projects': {}, 'events': {}, 'reviewed_keys': [],
                    'last_review_success': None, 'message_highwater': 0, 'reviews': {}}
        return json.loads(self.state_path.read_text())

    @contextmanager
    def lock(self):
        self.host_check()
        assert not self.vault.is_symlink(), 'vault symlink rejected'
        assert not self.meta.is_symlink(), 'register state symlink rejected'
        self.meta.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (self.meta / 'write.lock').open('a') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            yield

    def commit(self, writes):
        """Journaled roll-forward; state is the LAST write. A failed run never skips evidence."""
        journal = self.meta / 'pending.json'
        assert not journal.exists(), 'pending transaction exists: inspect, then use recover'
        items = []
        for relative, content in writes.items():
            p = self.path(relative)
            before = p.read_text() if p.exists() else None
            if before != content:
                items.append({'path': relative, 'before': digest(before) if before is not None else None,
                              'after': content, 'after_hash': digest(content)})
        if not items:
            return 0
        atomic(journal, canonical(items) + '\n')
        self.recover_locked()
        return len(items)

    def recover_locked(self):
        journal = self.meta / 'pending.json'
        items = json.loads(journal.read_text())
        # Preflight ALL destinations, so user edits after interruption stop recovery.
        for item in items:
            p = self.path(item['path'])
            current = digest(p.read_text()) if p.exists() else None
            assert current in (item['before'], item['after_hash']), 'concurrent edit; preserve and inspect ' + item['path']
        for item in items:
            p = self.path(item['path'])
            current = digest(p.read_text()) if p.exists() else None
            if current != item['after_hash']:
                atomic(p, item['after'])
            assert digest(p.read_text()) == item['after_hash']
        journal.unlink()

    def recover(self):
        with self.lock():
            self.recover_locked()

    def read(self, relative):
        p = self.path(relative)
        return p.read_text() if p.exists() else ''

    def block(self, text):
        assert text.count(START) == 1 and text.count(END) == 1, 'managed markers missing/duplicated; preserve note'
        a, b = text.index(START), text.index(END) + len(END)
        assert a < b, 'invalid managed markers'
        return text[a:b]

    def replace_block(self, text, new, prior_hash):
        old = self.block(text)
        assert digest(old) == prior_hash, 'user edited managed content; reconcile manually before writing'
        return text.replace(old, new, 1)

    def current(self, update):
        def lines(label, values):
            return f'**{label}:** ' + ('; '.join(values) if values else 'None established.') + '\n\n'
        evidence = update['evidence']
        body = START + '\n'
        body += '**Category:** ' + update['category'] + (' (provisional; intent unconfirmed)' if update['provisional'] else '') + '\n\n'
        body += '**Purpose:** ' + update['purpose'] + '\n\n'
        body += lines('What works', update['works']) + lines('Blockers / waiting / unverified', update['waiting'])
        body += '**Next action:** ' + update['next_action'] + '\n\n'
        body += '**Tests:** ' + '; '.join(k.replace('_', ' ') + ': ' + update['tests'][k] for k in ('passed', 'failed', 'not_run')) + '\n\n'
        body += '**Evidence:**\n' + ''.join('- ' + e['date'] + ' — ' + e['kind'] + ': ' + e['summary'] + ' (`' + e['ref'] + '`).\n' for e in evidence)
        body += '\n**References:**\n' + ''.join('- ' + ref + '\n' for ref in update['refs'])
        return body.rstrip() + '\n' + END

    def home(self, projects):
        body = START + '\n'
        for category in CATEGORIES:
            body += '## ' + category + '\n\n'
            matching = [p for p in projects.values() if p['category'] == category]
            body += ''.join('- [[' + p['path'][:-3] + '|' + p['title'] + ']]' + (' — provisional' if p['provisional'] else '') + '\n' for p in matching) if matching else '_None established._\n'
            body += '\n'
        return body.rstrip() + '\n' + END

    def verify_texts(self, writes):
        notes = {str(p.relative_to(self.vault)): p.read_text() for p in self.vault.rglob('*.md')} if self.vault.exists() else {}
        notes.update({p: t for p, t in writes.items() if p.endswith('.md')})
        for relative, text in notes.items():
            for target in re.findall(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]', text):
                target = target.split('#')[0]
                candidates = [target + '.md', str(Path(relative).parent / (target + '.md'))]
                assert any(p in notes for p in candidates), 'broken vault link: ' + relative + ' -> ' + target
        return len(notes)

    def scan(self, now=None):
        """No writes, tools, private reasoning, credentials, or project workers."""
        state = self.state()
        now = time.time() if now is None else now
        lower = (state['last_review_success'] or now - self.config.get('initial_days', 14) * 86400) - self.config.get('overlap_hours', 48) * 3600
        db = Path(self.config['session_db']).expanduser().resolve()
        known = set(state['reviewed_keys'])
        result = []
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
            conn.execute('PRAGMA query_only=ON')
            rows = conn.execute("SELECT m.id,m.session_id,m.role,m.content,m.timestamp,m.message_uid,s.title,s.source FROM messages m JOIN sessions s ON s.id=m.session_id WHERE m.role IN ('user','assistant') AND m.active=1 AND m.content IS NOT NULL AND m.content!='' AND m.timestamp<=? AND (m.timestamp>=? OR (m.id>? AND ?>0)) ORDER BY m.timestamp,m.id", (now, lower, state['message_highwater'], state['message_highwater']))
            maxid = conn.execute('SELECT coalesce(max(id),0) FROM messages WHERE timestamp<=?', (now,)).fetchone()[0]
            for mid, sid, role, content, ts, uid, title, source in rows:
                # Content identity also deduplicates compression-child copies with new UIDs.
                key = digest(role + '\n' + content)
                if key in known:
                    continue
                known.add(key)
                result.append({'id': mid, 'session_id': sid, 'role': role, 'date': timestamp(ts), 'timestamp': ts,
                               'source': source, 'title': title, 'key': key, 'content_hash': digest(content)})
            # Bound normal reviews chronologically. Include all ties and late records
            # at/before the prior cursor so advancing the highwater cannot skip them.
            limit = self.config.get('max_messages', 120)
            remaining = 0
            if len(result) > limit:
                cutoff = max(result[limit - 1]['timestamp'], state['last_review_success'] or 0)
                included = [m for m in result if m['timestamp'] <= cutoff]
                remaining = len(result) - len(included)
                result = included
                now = cutoff
                maxid = conn.execute('SELECT coalesce(max(id),0) FROM messages WHERE timestamp<=?', (now,)).fetchone()[0]
        # Metadata only: raw text remains in the original DB, never in vault/state/window.
        window = {'version': 1, 'lower': lower, 'upper': now, 'highwater': maxid,
                  'state_hash': digest(canonical(state)), 'messages': result,
                  'remaining_messages': remaining, 'has_more': remaining > 0}
        window['window_id'] = digest(canonical(window))
        return window

    def show(self, window, session=None):
        db = Path(self.config['session_db']).expanduser().resolve()
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
            for msg in window['messages']:
                if session and msg['session_id'] != session:
                    continue
                row = conn.execute('SELECT content FROM messages WHERE id=? AND active=1', (msg['id'],)).fetchone()
                assert row and digest(row[0]) == msg['content_hash'], 'session changed; rescan'
                yield {'id': msg['id'], 'session_id': msg['session_id'], 'role': msg['role'], 'date': msg['date'], 'content': row[0]}

    def apply(self, packet, window=None, dry_run=False):
        # dry-run never creates a lock, directory, journal, state or review watermark.
        if dry_run:
            return self.prepare(packet, window, True)
        with self.lock():
            assert not (self.meta / 'pending.json').exists(), 'pending transaction: inspect and recover first'
            return self.prepare(packet, window, False)

    def prepare(self, packet, window, dry_run):
        state = self.state()
        writes = {}
        changed = []
        if window:
            w = dict(window)
            wid = w.pop('window_id')
            assert digest(canonical(w)) == wid, 'modified review window'
            if wid in state['reviews']:
                return {'status': 'already_applied', 'writes': 0}
            assert window['state_hash'] == digest(canonical(state)), 'stale state; rescan'
            ids = {m['id'] for m in window['messages']}
            assert set(packet['review']['assessed_message_ids']) == ids, 'review coverage incomplete'
            # Re-read before applying; source edits/deletions invalidate the plan.
            for _ in self.show(window):
                pass
        assert len({u['project_id'] for u in packet.get('updates', [])}) == len(packet.get('updates', [])), 'duplicate update'
        for u in packet.get('updates', []):
            pid = u['project_id']
            assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', pid), 'invalid project ID'
            assert u['category'] in CATEGORIES and isinstance(u['provisional'], bool)
            assert u['evidence'], 'no evidence: leave project unchanged'
            assert all(k in u['tests'] for k in ('passed', 'failed', 'not_run'))
            assert len(u['title']) <= 100 and not any(x in u['title'] for x in ('[', ']', '\n'))
            assert len(canonical(u)) <= 12000, 'checkpoint too large; summarize'
            for e in u['evidence']:
                assert e['kind'] in ('historical report', 'filesystem verification', 'runtime verification', 'user intent')
                assert e['date'] and e['ref'] and e['summary']
                if window and e['kind'] == 'historical report':
                    assert e.get('message_id') in ids, 'historical evidence outside reviewed window'
            event_id = digest(canonical({k: v for k, v in u.items() if k != 'expected_sha256'}))
            if event_id in state['events']:
                continue
            previous = state['projects'].get(pid)
            names = {u['title'].casefold(), *(a.casefold() for a in u.get('aliases', []))}
            for other_id, other in state['projects'].items():
                assert other_id == pid or not names.intersection({other['title'].casefold(), *(a.casefold() for a in other.get('aliases', []))}), 'duplicate umbrella project'
            relative = previous['path'] if previous else 'Projects/' + pid + '.md'
            old = self.read(relative)
            expected = u.get('expected_sha256')
            assert expected == (digest(old) if old else None), 'read note first; changed note: ' + relative
            block = self.current(u)
            if previous:
                text = self.replace_block(old, block, previous['block_hash'])
            else:
                assert not self.path(relative).exists(), 'existing note; preserve and reconcile explicitly'
                # Unknown user notes must be checked manually before creating a project.
                for p in (self.vault / 'Projects').glob('*.md'):
                    if str(p.relative_to(self.vault)) not in {v['path'] for v in state['projects'].values()}:
                        assert u.get('checked_existing_notes') is True, 'read existing user project notes before adding projects'
                text = '# ' + u['title'] + '\n\n[[Home]]\n\n' + block + '\n\n## Personal notes\n\n'
            writes[relative] = text
            state['projects'][pid] = {'title': u['title'], 'path': relative, 'aliases': u.get('aliases', []), 'category': u['category'], 'provisional': u['provisional'], 'block_hash': digest(block)}
            state['events'][event_id] = {'project_id': pid, 'evidence': [{'date': e['date'], 'ref': e['ref']} for e in u['evidence']]}
            changed.append(pid)
        if changed or not self.path('Home.md').exists():
            home = self.home(state['projects'])
            if self.path('Home.md').exists():
                text = self.replace_block(self.read('Home.md'), home, state['home_block_hash'])
            else:
                text = '# Project register\n\nPrivate local notes. Open this folder as an Obsidian vault. Provisional categories express a proposed grouping, not a decision to park or finish work. Offline milestones do not establish deployment or gameplay acceptance.\n\n[[Weekly reviews/Review workflow|Weekly review workflow]]\n\n' + home + '\n\n## Personal notes\n\n'
            writes['Home.md'] = text
            state['home_block_hash'] = digest(home)
        if window:
            wid = window['window_id']
            summary = packet['review']['summary']
            assert summary.strip() and len(summary) < 5000
            relative = 'Weekly reviews/' + timestamp(window['upper'])[:10] + '-' + wid[:12] + '.md'
            assert not self.path(relative).exists(), 'review collision; preserve existing note'
            writes[relative] = '# Weekly project review — ' + timestamp(window['upper'])[:10] + '\n\n[[Home]]\n\nWindow: ' + timestamp(window['lower']) + ' to ' + timestamp(window['upper']) + '.\n\n' + summary + '\n\n**Projects updated:** ' + (', '.join('[[' + state['projects'][pid]['path'][:-3] + ']]' for pid in changed) or 'None: no new project evidence.') + '\n\n**Coverage:** ' + str(len(window['messages'])) + ' unique visible user/assistant messages assessed. This is a records review, not a project test run.\n'
            state['reviewed_keys'] = sorted(set(state['reviewed_keys']) | {m['key'] for m in window['messages']})
            state['message_highwater'] = window['highwater']
            state['last_review_success'] = window['upper']
            state['last_review_written_at'] = time.time()
            state['reviews'][wid] = relative
        workflow_path = 'Weekly reviews/Review workflow.md'
        if not self.path(workflow_path).exists():
            writes[workflow_path] = ('# Weekly review workflow\n\n[[Home]]\n\n'
                'On the configured host, load the Hermes `project-checkpoint` skill and request the weekly project review. '
                'The installed CLI invocation is `/project-checkpoint Run the weekly project review.`\n\n'
                'Review recent visible sessions from the last successful review with 48-hour overlap and deduplication; '
                'the first review covers 14 days plus overlap. Update only projects with evidence, preserve personal notes, '
                'and record progress only after verified writes. A review does not run project workers or rerun historical tests.\n\n'
                'The recurrence is arranged separately; this folder creates no scheduled job. '
                'Implementation and access requirements: `~/.hermes/skills/productivity/project-checkpoint/references/weekly-review.md`.\n\n'
                'Private bookkeeping lives in `.register/`. Keep this folder local; no sync or publishing was configured.\n')
        count = self.verify_texts(writes)
        writes['.register/state.json'] = canonical(state) + '\n'
        if dry_run:
            return {'status': 'dry_run', 'projects': changed, 'notes_verified': count, 'writes_planned': len(writes)}
        n = self.commit(writes)
        return {'status': 'applied', 'projects': changed, 'notes_verified': count, 'writes': n}

    def verify(self):
        state = self.state()
        assert not (self.meta / 'pending.json').exists(), 'unfinished transaction'
        count = self.verify_texts({})
        for p in state['projects'].values():
            assert digest(self.block(self.read(p['path']))) == p['block_hash'], 'managed section differs: ' + p['path']
        assert digest(self.block(self.read('Home.md'))) == state['home_block_hash']
        assert len({p['path'] for p in state['projects'].values()}) == len(state['projects'])
        return {'notes_verified': count, 'projects': len(state['projects']), 'reviews': len(state['reviews']), 'checkpoint_events': len(state['events']), 'last_review_success': state['last_review_success']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=DEFAULT_CONFIG)
    sub = parser.add_subparsers(dest='command', required=True)
    scan = sub.add_parser('scan')
    scan.add_argument('--output', type=Path)
    show = sub.add_parser('show')
    show.add_argument('--window', type=Path, required=True)
    show.add_argument('--session')
    apply = sub.add_parser('apply')
    apply.add_argument('--packet', type=Path, required=True)
    apply.add_argument('--window', type=Path)
    apply.add_argument('--dry-run', action='store_true')
    sub.add_parser('verify')
    sub.add_parser('recover')
    a = parser.parse_args()
    r = Register(json.loads(a.config.read_text()))
    if a.command == 'scan':
        value = r.scan()
        if a.output:
            atomic(a.output, canonical(value) + '\n')
            value = {'window_path': str(a.output), 'window_id': value['window_id'], 'messages': len(value['messages']), 'sessions': len({m['session_id'] for m in value['messages']}), 'lower': timestamp(value['lower']), 'upper': timestamp(value['upper']), 'remaining_messages': value['remaining_messages'], 'has_more': value['has_more']}
    elif a.command == 'show':
        for value in r.show(json.loads(a.window.read_text()), a.session):
            print(json.dumps(value, ensure_ascii=False))
        return
    elif a.command == 'apply':
        value = r.apply(json.loads(a.packet.read_text()), json.loads(a.window.read_text()) if a.window else None, a.dry_run)
    elif a.command == 'verify':
        value = r.verify()
    else:
        r.recover()
        value = {'status': 'recovered'}
    print(json.dumps(value, ensure_ascii=False))


if __name__ == '__main__':
    main()
