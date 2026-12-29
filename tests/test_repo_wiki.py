import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_MD = REPO / "skills" / "repo-wiki" / "SKILL.md"
CHECK_SCRIPT = REPO / "skills" / "repo-wiki" / "scripts" / "check_wiki_mermaid.py"


def make_fake_checker(directory: Path, body: str) -> Path:
    if os.name == "nt":
        script = directory / "fake_docserve_check.py"
        script.write_text(body, encoding="utf-8")
        checker = directory / "fake-docserve-check.cmd"
        checker.write_text(
            f'@echo off\r\n"{sys.executable}" -B "{script}" %*\r\n',
            encoding="utf-8",
        )
        return checker
    checker = directory / "fake-docserve-check"
    checker.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    checker.chmod(0o755)
    return checker


class RepoWikiSkillTests(unittest.TestCase):
    def test_skill_frontmatter_and_script_permissions(self):
        self.assertTrue(SKILL_MD.is_file(), f"Missing {SKILL_MD}")
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        frontmatter = text.split("\n---\n", 1)[0]
        self.assertIn("name: repo-wiki\n", frontmatter)
        self.assertRegex(frontmatter, r"(?m)^description: \S+")
        self.assertNotIn("disable-model-invocation", frontmatter)

        self.assertTrue(CHECK_SCRIPT.is_file(), f"Missing {CHECK_SCRIPT}")
        if os.name != "nt":
            mode = CHECK_SCRIPT.stat().st_mode
            self.assertTrue(mode & stat.S_IXUSR, "check_wiki_mermaid.py must be executable")

    def test_clean_pass_and_skips_temp_and_hidden_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / "wiki"
            (wiki / "sub").mkdir(parents=True)
            (wiki / "temp").mkdir()
            (wiki / ".hidden").mkdir()

            (wiki / "index.md").write_text("# Index\n\n```mermaid\nflowchart LR\n  A --> B\n```\n", encoding="utf-8")
            (wiki / "sub" / "storage.md").write_text("# Storage\n", encoding="utf-8")
            # Files under temp/ and hidden directories must be ignored even if broken.
            (wiki / "temp" / "draft.md").write_text("<OVERVIEW>stray</OVERVIEW>\n", encoding="utf-8")
            (wiki / ".hidden" / "cache.md").write_text("</OVERVIEW>\n", encoding="utf-8")

            log_path = root / "invocations.txt"
            checker = make_fake_checker(
                root,
                f"""import json, pathlib, sys
log = pathlib.Path({str(log_path)!r})
with log.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps(sys.argv[1:]) + "\\n")
md_file = sys.argv[2]
print(json.dumps({{
    "schema_version": 1,
    "mode": "render",
    "files": [{{"path": md_file, "status": "passed", "diagrams": [], "errors": []}}],
    "errors": [],
    "summary": {{"files": 1, "diagrams": 0, "failed": 0, "exit_code": 0}},
}}))
sys.exit(0)
""",
            )

            proc = subprocess.run(
                [sys.executable, "-B", str(CHECK_SCRIPT), str(wiki), "--checker", str(checker), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report["summary"]["ok"])
            self.assertEqual(report["summary"]["files_checked"], 2)
            self.assertEqual(report["summary"]["failed_files"], 0)
            self.assertEqual(report["summary"]["stray_overview_tags"], 0)

            invocations = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(invocations), 2)
            for argv in invocations:
                self.assertEqual(argv[0], "mermaid")
                self.assertIn("--render", argv)
                self.assertIn("--json", argv)

    def test_detects_mermaid_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / "wiki"
            wiki.mkdir()
            good = wiki / "good.md"
            bad = wiki / "bad.md"
            good.write_text("# Good\n", encoding="utf-8")
            bad.write_text("# Bad\n\n```mermaid\nbad syntax\n```\n", encoding="utf-8")

            checker = make_fake_checker(
                root,
                """import json, pathlib, sys
md_file = sys.argv[2]
is_bad = pathlib.Path(md_file).name == "bad.md"
payload = {
    "schema_version": 1,
    "mode": "render",
    "files": [{
        "path": md_file,
        "status": "failed" if is_bad else "passed",
        "diagrams": [{
            "index": 1,
            "line": 3,
            "status": "failed" if is_bad else "passed",
            "checks": [{"theme": "light", "status": "failed" if is_bad else "passed", "message": "Parse error" if is_bad else ""}],
        }] if is_bad else [],
        "errors": [],
    }],
    "errors": [],
    "summary": {"files": 1, "diagrams": 1 if is_bad else 0, "failed": 1 if is_bad else 0, "exit_code": 1 if is_bad else 0},
}
print(json.dumps(payload))
sys.exit(1 if is_bad else 0)
""",
            )

            proc = subprocess.run(
                [sys.executable, "-B", str(CHECK_SCRIPT), str(wiki), "--checker", str(checker), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertFalse(report["summary"]["ok"])
            self.assertEqual(report["summary"]["files_checked"], 2)
            self.assertEqual(report["summary"]["failed_files"], 1)
            by_name = {Path(item["path"]).name: item for item in report["files"]}
            self.assertTrue(by_name["good.md"]["ok"])
            self.assertFalse(by_name["bad.md"]["ok"])
            self.assertEqual(len(by_name["bad.md"]["mermaid"]["failed_diagrams"]), 1)

    def test_detects_stray_overview_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "overview.md"
            md.write_text("# Title\n<OVERVIEW>\nSome text\n</OVERVIEW>\n", encoding="utf-8")

            checker = make_fake_checker(
                root,
                """import json, sys
print(json.dumps({
    "schema_version": 1,
    "mode": "render",
    "files": [{"path": sys.argv[2], "status": "passed", "diagrams": [], "errors": []}],
    "errors": [],
    "summary": {"files": 1, "diagrams": 0, "failed": 0, "exit_code": 0},
}))
sys.exit(0)
""",
            )

            proc = subprocess.run(
                [sys.executable, "-B", str(CHECK_SCRIPT), str(md), "--checker", str(checker)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertNotIn("checker error:", proc.stdout)
            self.assertIn("stray tag line 2: <OVERVIEW>", proc.stdout)
            self.assertIn("stray tag line 4: </OVERVIEW>", proc.stdout)
            self.assertIn("stray_overview_tags=2", proc.stdout)

    def test_resolves_checker_from_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "index.md"
            md.write_text("# Index\n", encoding="utf-8")
            make_fake_checker(
                root,
                """import json, sys
print(json.dumps({
    "schema_version": 1,
    "mode": "render",
    "files": [{"path": sys.argv[2], "status": "passed", "diagrams": [], "errors": []}],
    "errors": [],
    "summary": {"files": 1, "diagrams": 0, "failed": 0, "exit_code": 0},
}))
sys.exit(0)
""",
            )
            env = {**os.environ, "PATH": os.pathsep.join([str(root), os.environ.get("PATH", "")])}
            proc = subprocess.run(
                [sys.executable, "-B", str(CHECK_SCRIPT), str(md), "--checker", "fake-docserve-check", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report["summary"]["ok"])


if __name__ == "__main__":
    unittest.main()
