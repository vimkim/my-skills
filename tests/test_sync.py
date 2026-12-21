import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

if os.name == 'nt':
    import _winapi

REPO = Path(__file__).resolve().parents[1]


def is_link(path):
    return path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction())


def make_dir_link(link, target):
    link = Path(link)
    target = Path(target)
    if os.name == 'nt':
        _winapi.CreateJunction(str(target.resolve()), str(link))
    else:
        link.symlink_to(target)


class SyncCommands(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='test-collection-sync-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'collection'
        self.root.mkdir()
        (self.root / 'skills').mkdir()
        shutil.copy2(REPO / 'justfile', self.root)
        shutil.copytree(REPO / 'scripts', self.root / 'scripts')
        (self.root / 'collection-sync.json').write_text(json.dumps({'version': 1, 'collection': 'example/collection', 'collections': {'example/collection': '.'}}))
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.env = dict(os.environ)
        real_home = Path.home()
        if os.name == 'nt' and self.env.get('LOCALAPPDATA'):
            default_mise_data = Path(self.env['LOCALAPPDATA']) / 'mise'
        else:
            default_mise_data = Path(self.env.get('XDG_DATA_HOME', str(real_home / '.local/share'))) / 'mise'
        default_mise_config = Path(self.env.get('XDG_CONFIG_HOME', str(real_home / '.config'))) / 'mise'
        self.env.setdefault('MISE_DATA_DIR', str(default_mise_data))
        self.env.setdefault('MISE_CONFIG_DIR', str(default_mise_config))
        self.mise_tmp = tempfile.TemporaryDirectory(prefix='test-collection-mise-')
        self.addCleanup(self.mise_tmp.cleanup)
        mise_root = Path(self.mise_tmp.name)
        self.env.setdefault('MISE_CACHE_DIR', str(mise_root / 'cache'))
        self.env.setdefault('MISE_STATE_DIR', str(mise_root / 'state'))
        self.env['SKILLS_SYNC_PYTHON'] = sys.executable
        for key, value in {'HOME': self.home, 'CODEX_HOME': self.home / '.codex',
                           'CLAUDE_CONFIG_DIR': self.home / '.claude',
                           'XDG_STATE_HOME': self.home / '.local/state',
                           'XDG_CONFIG_HOME': self.home / '.config',
                           'XDG_CACHE_HOME': self.home / '.cache',
                           'XDG_DATA_HOME': self.home / '.local/share',
                           'npm_config_cache': self.home / '.npm', 'TMPDIR': self.base,
                           'GIT_CONFIG_GLOBAL': os.devnull}.items():
            self.env[key] = str(value)
        if os.name == 'nt':
            self.env['USERPROFILE'] = str(self.home)
            self.env['TEMP'] = str(self.base)
            self.env['TMP'] = str(self.base)
            if self.home.drive:
                self.env['HOMEDRIVE'] = self.home.drive
                self.env['HOMEPATH'] = str(self.home)[len(self.home.drive):]
        self.env['SKILLS_SYNC_INSTALLER'] = json.dumps([sys.executable, str(REPO / 'tests/fake_installer.py')])
        self.state = self.home / '.local/state/skill-collections/state.json'
        self.lock = self.home / '.agents/.skill-lock.json'

    def skill(self, name='alpha', body='Original'):
        folder = self.root / 'skills' / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: Fixture skill.\n---\n{body}\n')
        (folder / 'resources').mkdir(exist_ok=True)
        (folder / 'resources/data.txt').write_text(body)
        script = folder / 'resources/run.sh'
        script.write_text('#!/bin/sh\nexit 0\n')
        script.chmod(0o755)
        return folder

    def run_sync(self, dry=False, code=0):
        run = subprocess.run(['just', '--justfile', str(self.root / 'justfile'), 'sync-dry-run' if dry else 'sync'], cwd=self.root, env=self.env, text=True, encoding='utf-8', errors='replace', capture_output=True)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def snapshot(self):
        entries = {}
        ignored = self.home / 'AppData' if os.name == 'nt' else None
        for directory, dirs, files in os.walk(self.base, followlinks=False):
            kept_dirs = []
            for name in dirs:
                p = Path(directory) / name
                if p == ignored:
                    continue
                rel = str(p.relative_to(self.base))
                if is_link(p):
                    entries[rel] = ('link', os.readlink(p))
                else:
                    entries[rel] = ('dir',)
                    kept_dirs.append(name)
            dirs[:] = kept_dirs
            for name in files:
                p = Path(directory) / name
                rel = str(p.relative_to(self.base))
                if is_link(p):
                    entries[rel] = ('link', os.readlink(p))
                else:
                    entries[rel] = ('file', p.read_bytes(), p.stat().st_mode)
        return entries

    def installed(self, name='alpha'):
        return self.home / '.agents/skills' / name

    def test_first_update_new_and_idempotent(self):
        self.skill()
        self.run_sync()
        self.assertEqual((self.installed() / 'resources/data.txt').read_text(), 'Original')
        self.assertEqual((self.home / '.claude/skills/alpha').resolve(), self.installed())
        before = self.snapshot()
        self.assertIn('unchanged: alpha', self.run_sync())
        self.assertEqual(before, self.snapshot())
        self.skill(body='Changed')
        self.skill('beta')
        self.run_sync()
        self.assertEqual((self.installed() / 'resources/data.txt').read_text(), 'Changed')
        self.assertTrue(self.installed('beta').is_dir())

    def test_dry_run_and_empty_and_removal(self):
        self.assertIn('empty collection', self.run_sync(dry=True))
        self.skill()
        before = self.snapshot()
        self.assertIn('add: alpha', self.run_sync(dry=True))
        self.assertEqual(before, self.snapshot())
        self.run_sync()
        shutil.rmtree(self.root / 'skills/alpha')
        before = self.snapshot()
        self.assertIn('remove: alpha', self.run_sync(dry=True))
        self.assertEqual(before, self.snapshot())
        self.run_sync()
        self.assertFalse(self.installed().exists())

    def test_native_local_ownership_warning_uses_verified_installer_output(self):
        self.skill()
        for mode in ('legacy', 'xdg', 'wrong-source', ''):
            with self.subTest(mode=mode):
                self.env['TEST_INSTALLER_LOCAL_LOCK'] = mode
                self.skill(body='Changed for ' + mode)
                preview = self.run_sync(dry=True)
                self.assertNotIn('deprecated', preview)
                output = self.run_sync()
                self.assertEqual('manual ownership-bootstrap workaround is deprecated' in output,
                                 mode in ('legacy', 'xdg'))
                self.assertEqual(json.loads(self.state.read_text())['skills']['alpha']['owner'],
                                 'example/collection')
        (self.installed() / 'resources/data.txt').write_text('Local edit')
        self.assertIn('installed files were edited', self.run_sync(code=2))

    def test_edited_and_independent(self):
        self.skill()
        self.run_sync()
        target = self.installed() / 'resources/data.txt'
        target.write_text('Local edit')
        self.skill('beta')
        self.assertIn('installed files were edited', self.run_sync(code=2))
        self.assertEqual(target.read_text(), 'Local edit')
        self.assertTrue(self.installed('beta').is_dir())

    def test_untracked_same_bytes_still_conflict(self):
        self.skill()
        self.run_sync()
        self.state.unlink()
        before = self.snapshot()
        self.assertIn('untracked/manual', self.run_sync(code=2))
        self.assertEqual(before, self.snapshot())

    def test_github_and_local_metadata_adoption(self):
        for source_type, source in [('github', 'example/collection'), ('local', str(self.root))]:
            with self.subTest(source_type=source_type):
                self.skill()
                self.run_sync()
                self.state.unlink()
                self.lock.write_text(json.dumps({'version': 3, 'skills': {'alpha': {'sourceType': source_type, 'source': source}}}))
                self.assertIn('adopt: alpha', self.run_sync())
                self.assertEqual(json.loads(self.state.read_text())['skills']['alpha']['owner'], 'example/collection')
                self.assertNotIn('alpha', json.loads(self.lock.read_text())['skills'])

    def test_other_github_source_conflicts(self):
        self.skill()
        self.run_sync()
        self.lock.write_text(json.dumps({'version': 3, 'skills': {'alpha': {'sourceType': 'github', 'source': 'other/repository'}}}))
        before = self.snapshot()
        self.run_sync(code=2)
        self.assertEqual(before, self.snapshot())

    def test_old_github_copy_cannot_prove_no_edits(self):
        self.skill()
        self.run_sync()
        self.state.unlink()
        self.lock.write_text(json.dumps({'version': 3, 'skills': {'alpha': {'sourceType': 'github', 'source': 'example/collection'}}}))
        self.skill(body='New source')
        before = self.snapshot()
        self.run_sync(code=2)
        self.assertEqual(before, self.snapshot())

    def test_installer_failures_leave_previous_files_and_ownership(self):
        self.skill()
        self.run_sync()
        self.skill(body='Changed')
        self.skill('beta')
        for failure in ('partial', 'verification', 'link'):
            with self.subTest(failure=failure):
                self.env['TEST_INSTALLER_FAILURE'] = failure
                before = self.snapshot()
                self.run_sync(code=1)
                self.assertEqual(before, self.snapshot())

    def test_incomplete_scan_and_malformed_state_leave_all_unchanged(self):
        self.skill()
        self.run_sync()
        (self.root / 'skills/broken').mkdir()
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())
        (self.root / 'skills/broken').rmdir()
        self.state.write_text('{broken json')
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())

    def test_malformed_installer_metadata_and_symlink_parent(self):
        self.skill()
        self.run_sync()
        self.lock.write_text('{"version": 99, "skills": {}}')
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())
        self.lock.unlink()
        original = self.home / '.agents'
        moved = self.home / 'moved-agents'
        original.rename(moved)
        make_dir_link(original, moved)
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())

    def test_missing_container_and_missing_git_fail_closed(self):
        shutil.rmtree(self.root / 'skills')
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())
        (self.root / 'skills').mkdir()
        shutil.rmtree(self.root / '.git')
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())

    def test_link_escape_and_legacy_shadow_are_preserved(self):
        self.skill()
        self.run_sync()
        link = self.home / '.claude/skills/alpha'
        link.unlink()
        make_dir_link(link, self.root / 'skills/alpha')
        before = self.snapshot()
        self.run_sync(code=2)
        self.assertEqual(before, self.snapshot())
        link.unlink()
        make_dir_link(link, self.installed())
        shadow = self.home / '.codex/skills/alpha'
        shadow.mkdir(parents=True)
        (shadow / 'SKILL.md').write_text('User skill')
        before = self.snapshot()
        self.run_sync(code=2)
        self.assertEqual(before, self.snapshot())

    def test_installer_ignored_directories_do_not_break_verification(self):
        folder = self.skill()
        for relative in ('__pycache__', 'resources/__pycache__', 'resources/deep/__pycache__'):
            cache = folder / relative
            cache.mkdir(parents=True)
            (cache / 'x.cpython-312.pyc').write_bytes(b'cache')
        self.run_sync()
        self.assertFalse((self.installed() / 'resources/__pycache__').exists())
        self.assertIn('unchanged: alpha', self.run_sync())
        (folder / 'resources/__pycache__/x.cpython-312.pyc').write_bytes(b'rebuilt')
        self.assertIn('unchanged: alpha', self.run_sync())

    def test_cache_created_in_installed_copy_is_not_an_edit(self):
        self.skill()
        self.run_sync()
        cache = self.installed() / 'resources/__pycache__'
        cache.mkdir()
        (cache / 'run.cpython-312.pyc').write_bytes(b'cache')
        self.assertIn('unchanged: alpha', self.run_sync())
        self.skill(body='Changed')
        self.run_sync()
        self.assertEqual((self.installed() / 'resources/data.txt').read_text(), 'Changed')

    def test_file_named_like_an_ignored_directory_is_still_verified(self):
        folder = self.skill()
        (folder / '__pycache__').write_text('regular file')
        self.run_sync()
        self.assertEqual((self.installed() / '__pycache__').read_text(), 'regular file')
        (self.installed() / '__pycache__').write_text('edited')
        self.assertIn('installed files were edited', self.run_sync(code=2))

    def test_source_content_the_installer_drops_fails_verification_instead_of_vanishing(self):
        for dropped in ('metadata.json', '__pypackages__/pkg.py', '.git/HEAD'):
            with self.subTest(dropped=dropped):
                folder = self.skill()
                (folder / dropped).parent.mkdir(parents=True, exist_ok=True)
                (folder / dropped).write_text('content')
                self.assertIn('installer verification failed for alpha', self.run_sync(code=1))
                top = folder / Path(dropped).parts[0]
                shutil.rmtree(top) if top.is_dir() else top.unlink()

    def test_source_symlink_rejected(self):
        folder = self.skill()
        escape = folder / 'escape'
        if os.name == 'nt':
            try:
                escape.symlink_to('/etc/passwd')
            except OSError:
                make_dir_link(escape, self.base)
        else:
            escape.symlink_to('/etc/passwd')
        before = self.snapshot()
        self.run_sync(code=1)
        self.assertEqual(before, self.snapshot())

    def test_symlink_named_like_an_ignored_directory_is_rejected(self):
        folder = self.skill()
        make_dir_link(folder / '__pycache__', folder / 'resources')
        self.run_sync(code=1)


if __name__ == '__main__':
    unittest.main()
