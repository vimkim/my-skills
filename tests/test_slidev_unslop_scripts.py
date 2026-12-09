"""Tests for slidev-unslop plain-text export and deterministic deck content lint."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "skills/slidev-unslop/assets/scripts"
)
EXPORT_TEXT = SCRIPTS_DIR / "export_text.mjs"
LINT_DECK = SCRIPTS_DIR / "lint_deck.mjs"
NODE = shutil.which("node")


def make_valid_deck(root: Path) -> None:
    (root / "public" / "assets").mkdir(parents=True, exist_ok=True)
    (root / "public" / "assets" / "diagram.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><text>OK</text></svg>\n',
        encoding="utf-8",
    )
    (root / "deck-lint.config.json").write_text(
        json.dumps(
            {
                "staleTerms": [
                    "legacy-term",
                    {"term": "79%", "pattern": "(?:^|[^\\d.])79%", "flags": "g"},
                ],
                "extraDocs": ["CHECKLIST.md"],
            }
        ),
        encoding="utf-8",
    )
    (root / "CHECKLIST.md").write_text("Clean checklist.\n", encoding="utf-8")

    slides_md = """---
theme: default
duration: 5min
---

# Overview &amp; Metrics

<div class="grid grid-cols-2">
  <img src="/assets/diagram.svg" alt="diagram" />
  <MediaSlot src="/media/pending.gif" filename="pending.gif" label="Pending" hint="todo" />
</div>

| Tool | Files | Lines |
| --- | ---: | ---: |
| Python | 3 | 120 |
| Shell | 2 | 80 |
| **Total** | **5** | **200** |

<!--
[00:00 - 02:30] Overview
First slide spoken note with `just lint`.
-->

---

# Code Breakdown

```bash
# fence with --- inside
echo "---"
```

<pre class="cli-body">
 Language            Files        Lines         Code     Comments
------------------------------------------------------------------
 Python                  3          120           90           10
 Shell                   2           80           60           10
------------------------------------------------------------------
 Total                   5          200          150           20
</pre>

<!--
[02:30 - 05:00] Breakdown
Second slide spoken note.
-->
"""
    (root / "slides.md").write_text(slides_md, encoding="utf-8")

    speaker_script = """# Speaker Script

### 1. Overview (`00:00 - 02:30`)

> First slide spoken note with `just lint`.
*(pause)*

### 2. Breakdown (`02:30 - 05:00`)

> Second slide spoken note.
"""
    (root / "SPEAKER_SCRIPT.md").write_text(speaker_script, encoding="utf-8")


@unittest.skipUnless(NODE, "Node.js is required to test slidev-unslop scripts")
class SlidevUnslopScriptsTests(unittest.TestCase):
    def run_node(self, script: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [NODE, str(script), *args],
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=10,
        )

    def test_export_text_strips_markup_handles_notes_and_out_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)

            res = self.run_node(EXPORT_TEXT, [], root)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("# Plain-Text Slide Export (2 slides)", res.stdout)
            self.assertIn("## Slide 1: Overview & Metrics", res.stdout)
            self.assertIn("## Slide 2: Code Breakdown", res.stdout)
            self.assertNotIn("Speaker Note", res.stdout)
            self.assertNotIn("<div", res.stdout)
            self.assertIn("markup_overhead=", res.stderr)

            out_file = root / "plain.md"
            res_notes = self.run_node(
                EXPORT_TEXT, ["--with-notes", "--out", str(out_file)], root
            )
            self.assertEqual(res_notes.returncode, 0, res_notes.stderr)
            self.assertEqual(res_notes.stdout, "")
            exported = out_file.read_text(encoding="utf-8")
            self.assertIn("**Speaker Note:**", exported)
            self.assertIn("> [00:00 - 02:30] Overview", exported)

    def test_export_text_rejects_bad_args_and_handles_no_headmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck = root / "deck.md"
            deck.write_text("# First\n\nHello\n\n---\n\n# Second\n\nWorld\n", encoding="utf-8")

            res = self.run_node(EXPORT_TEXT, ["--slides", str(deck)], root)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("## Slide 1: First", res.stdout)
            self.assertIn("## Slide 2: Second", res.stdout)

            bad = self.run_node(EXPORT_TEXT, ["--unknown-flag"], root)
            self.assertEqual(bad.returncode, 2)
            missing_out = self.run_node(EXPORT_TEXT, ["--out"], root)
            self.assertEqual(missing_out.returncode, 2)

    def test_lint_deck_passes_valid_deck(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            res = self.run_node(LINT_DECK, [], root)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[lint_deck] PASS (2 slides, 1 required assets, 2 total-table(s) verified, 0 errors).", res.stdout)
            self.assertIn("Pending optional MediaSlot asset: public/media/pending.gif", res.stdout)

    def test_lint_deck_catches_hardcoded_slide_refs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            slides = root / "slides.md"
            slides.write_text(
                slides.read_text(encoding="utf-8").replace(
                    "Second slide spoken note.", "See Slide 1 and 5·6번의 문제."
                ),
                encoding="utf-8",
            )
            res = self.run_node(LINT_DECK, [], root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("[ERROR][slide-ref]", res.stderr)
            self.assertIn("5·6번의 문제", res.stderr)
            self.assertIn("Slide 1", res.stderr)

    def test_lint_deck_catches_stale_terms_in_svg_and_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            (root / "public" / "assets" / "diagram.svg").write_text(
                '<svg><text>7.379% ok legacy-term bad</text></svg>', encoding="utf-8"
            )
            (root / "CHECKLIST.md").write_text("Old 79% stat.\n", encoding="utf-8")

            res = self.run_node(LINT_DECK, ["--ban", "79%"], root)
            self.assertEqual(res.returncode, 1)
            self.assertIn('[ERROR][stale-term] public/assets/diagram.svg contains banned stale term "legacy-term"', res.stderr)
            self.assertIn('[ERROR][stale-term] CHECKLIST.md contains banned stale term "79%"', res.stderr)
            self.assertNotIn('diagram.svg contains banned stale term "79%"', res.stderr)

    def test_lint_deck_catches_table_math_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            slides = root / "slides.md"
            text = slides.read_text(encoding="utf-8")
            text = text.replace("| **Total** | **5** | **200** |", "| **Total** | **6** | **200** |")
            text = text.replace("Python                  3          120           90           10", "Python                  3          120          115           10")
            text = text.replace("Total                   5          200          150           20", "Total                   5          200          170           20")
            slides.write_text(text, encoding="utf-8")

            res = self.run_node(LINT_DECK, [], root)
            self.assertEqual(res.returncode, 1)
            self.assertIn('[ERROR][table-math] Slide 1 table column "Files" sums to 5 != Total 6', res.stderr)
            self.assertIn('[ERROR][table-math] Slide 2 <pre> table "code" sums to 175 != Total 170', res.stderr)
            self.assertIn('[ERROR][table-math] Slide 2 row "Python" has Code(115) + Comments(10) > Lines(120)', res.stderr)

    def test_lint_deck_catches_missing_assets_and_strict_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            (root / "public" / "assets" / "diagram.svg").unlink()

            res = self.run_node(LINT_DECK, ["--strict-media"], root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("[ERROR][asset-exists] Missing referenced file: public/assets/diagram.svg", res.stderr)
            self.assertIn("[ERROR][asset-exists] Missing MediaSlot file (--strict-media): public/media/pending.gif", res.stderr)

    def test_lint_deck_catches_timeline_and_speaker_script_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_deck(root)
            slides = root / "slides.md"
            slides.write_text(
                slides.read_text(encoding="utf-8").replace(
                    "[02:30 - 05:00]", "[02:45 - 04:50]"
                ),
                encoding="utf-8",
            )
            res = self.run_node(LINT_DECK, [], root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("[ERROR][timeline] Slide 2 starts at 02:45, expected 02:30", res.stderr)
            self.assertIn("[ERROR][timeline] Final Slide 2 ends at 04:50 instead of 05:00", res.stderr)
            self.assertIn("[ERROR][speaker-script] Slide 2 timestamp drift", res.stderr)

            # Fix timeline, break script text
            make_valid_deck(root)
            (root / "SPEAKER_SCRIPT.md").write_text(
                (root / "SPEAKER_SCRIPT.md")
                .read_text(encoding="utf-8")
                .replace("Second slide spoken note.", "Different spoken words."),
                encoding="utf-8",
            )
            res2 = self.run_node(LINT_DECK, [], root)
            self.assertEqual(res2.returncode, 1)
            self.assertIn("[ERROR][speaker-script] Slide 2 spoken text drift", res2.stderr)


if __name__ == "__main__":
    unittest.main()
