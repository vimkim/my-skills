"""The legacy entry point delegates to docserve without interpreting documents."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/markdown-write/scripts/check_mermaid_blocks.mjs"
def resolve_node():
    candidate = shutil.which("node")
    if not candidate:
        return None
    result = subprocess.run(
        [candidate, "-p", "process.execPath"],
        text=True,
        capture_output=True,
        timeout=10,
    )
    resolved = result.stdout.strip()
    if result.returncode == 0 and resolved and Path(resolved).is_file():
        return resolved
    return candidate


NODE = resolve_node()


@unittest.skipUnless(NODE, "Node is required only to test the compatibility entry point")
class MermaidCompatibility(unittest.TestCase):
    def test_arguments_output_and_exit_status_pass_through(self):
        with tempfile.TemporaryDirectory() as directory:
            args = ["한글 review #1's ?.md", "other $(literal).md", "--render", "--json"]
            if os.name == "nt":
                shutil.copy2(sys.executable, Path(directory) / "docserve-check.exe")
                (Path(directory) / "mermaid").write_text(
                    "import json, os, sys\n"
                    "sys.stdout.reconfigure(encoding=\"utf-8\")\n"
                    "print(json.dumps(sys.argv, ensure_ascii=False))\n"
                    "print('checker diagnostic', file=sys.stderr)\n"
                    "sys.exit(int(os.environ['CHECK_EXIT_CODE']))\n",
                    encoding="utf-8",
                )
                path_entries = [directory, str(Path(sys.executable).parent)]
                if sys.base_exec_prefix not in path_entries:
                    path_entries.append(sys.base_exec_prefix)
                base_env = {**os.environ, "PATH": os.pathsep.join(path_entries), "PYTHONUTF8": "1"}
                run_kwargs = {"cwd": directory, "timeout": 10}
            else:
                command = Path(directory) / "docserve-check"
                command.write_text(f"#!{sys.executable}\n" + """import json, os, sys
print(json.dumps(sys.argv[1:], ensure_ascii=False))
print('checker diagnostic', file=sys.stderr)
sys.exit(int(os.environ['CHECK_EXIT_CODE']))
""", encoding="utf-8")
                command.chmod(0o755)
                base_env = {**os.environ, "PATH": directory}
                run_kwargs = {"timeout": 5}
            for status in (0, 1, 2):
                with self.subTest(status=status):
                    result = subprocess.run([NODE, str(SCRIPT), *args], text=True,
                                            encoding="utf-8", capture_output=True,
                                            env={**base_env, "CHECK_EXIT_CODE": str(status)},
                                            **run_kwargs)
                    self.assertEqual(result.returncode, status)
                    self.assertEqual(json.loads(result.stdout), ["mermaid", *args])
                    self.assertEqual(result.stderr, "checker diagnostic\n")

    def test_missing_command_returns_actionable_environment_error(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([NODE, str(SCRIPT), "document.md"], text=True,
                                    encoding="utf-8", capture_output=True,
                                    env={**os.environ, "PATH": directory}, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("docserve-check is unavailable", result.stderr)
        self.assertIn("checker support", result.stderr)


if __name__ == "__main__":
    unittest.main()
