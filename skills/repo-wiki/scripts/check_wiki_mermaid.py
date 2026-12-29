#!/usr/bin/env python3
"""Validate generated CodeWiki Markdown files for Mermaid failures and stray XML tags."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

OVERVIEW_TAG_RE = re.compile(r"</?OVERVIEW>")


def discover_markdown_files(target: Path) -> list[Path]:
    """Return sorted Markdown files under target, skipping temp/ and hidden dirs."""
    if target.is_file():
        return [target]
    if not target.is_dir():
        raise FileNotFoundError(f"Target path does not exist: {target}")

    found: list[Path] = []
    for path in sorted(target.rglob("*.md")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(target).parts[:-1]
        if any(part == "temp" or part.startswith(".") for part in rel_parts):
            continue
        found.append(path)
    return found


def find_stray_overview_tags(md_path: Path) -> list[dict[str, object]]:
    """Scan a Markdown file for stray <OVERVIEW> or </OVERVIEW> tags."""
    hits: list[dict[str, object]] = []
    text = md_path.read_text(encoding="utf-8", errors="replace")
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in OVERVIEW_TAG_RE.finditer(line):
            hits.append({"line": line_no, "tag": match.group(0)})
    return hits


def resolve_checker(checker: str) -> str:
    if os.name == "nt":
        resolved = shutil.which(checker)
        if resolved:
            return resolved
    return checker


def check_mermaid_with_docserve(md_path: Path, checker: str) -> dict[str, object]:
    """Run docserve-check mermaid --render --json on a single file and summarize failures."""
    cmd = [resolve_checker(checker), "mermaid", str(md_path), "--render", "--json"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        return {
            "ok": False,
            "failed_diagrams": [],
            "errors": [f"Failed to invoke {checker!r}: {exc}"],
            "returncode": 127,
        }

    errors: list[str] = []
    failed_diagrams: list[dict[str, object]] = []
    payload: dict[str, object] | None = None

    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
            if isinstance(parsed, dict):
                payload = parsed
            else:
                errors.append("Checker JSON output must be an object")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON from {checker}: {exc}")
    elif proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit code {proc.returncode}"
        errors.append(f"Checker failed without JSON output: {detail}")

    if payload is not None:
        for err in payload.get("errors") or []:
            if isinstance(err, dict):
                errors.append(str(err.get("message") or err))
            else:
                errors.append(str(err))

        for file_entry in payload.get("files") or []:
            if not isinstance(file_entry, dict):
                continue
            for err in file_entry.get("errors") or []:
                if isinstance(err, dict):
                    errors.append(str(err.get("message") or err))
                else:
                    errors.append(str(err))
            for diagram in file_entry.get("diagrams") or []:
                if not isinstance(diagram, dict):
                    continue
                if diagram.get("status") in ("failed", "error"):
                    messages = [
                        f"{chk.get('theme') or 'syntax'}: {chk.get('message')}"
                        for chk in (diagram.get("checks") or [])
                        if isinstance(chk, dict) and chk.get("status") in ("failed", "error") and chk.get("message")
                    ]
                    failed_diagrams.append(
                        {
                            "index": diagram.get("index"),
                            "line": diagram.get("line"),
                            "status": diagram.get("status"),
                            "messages": messages,
                        }
                    )
            if file_entry.get("status") in ("failed", "error") and not failed_diagrams and not errors:
                errors.append(f"File check reported status={file_entry.get('status')}")

        summary = payload.get("summary")
        if isinstance(summary, dict):
            failed_count = summary.get("failed")
            if isinstance(failed_count, int) and failed_count > 0 and not failed_diagrams and not errors:
                errors.append(f"Checker summary reported {failed_count} failed diagram(s)")

    if proc.returncode != 0 and not failed_diagrams and not errors:
        detail = proc.stderr.strip() or f"exit code {proc.returncode}"
        errors.append(f"Checker exited {proc.returncode}: {detail}")

    ok = proc.returncode == 0 and not failed_diagrams and not errors
    return {
        "ok": ok,
        "failed_diagrams": failed_diagrams,
        "errors": errors,
        "returncode": proc.returncode,
    }


def inspect_target(target: Path, checker: str) -> dict[str, object]:
    """Validate all discovered Markdown files and build the structured report."""
    files = discover_markdown_files(target)
    results: list[dict[str, object]] = []
    failed_files = 0
    stray_tag_count = 0

    for md_path in files:
        mermaid_res = check_mermaid_with_docserve(md_path, checker)
        stray_tags = find_stray_overview_tags(md_path)
        file_ok = bool(mermaid_res["ok"]) and not stray_tags
        if not file_ok:
            failed_files += 1
        stray_tag_count += len(stray_tags)
        results.append(
            {
                "path": str(md_path),
                "ok": file_ok,
                "mermaid": mermaid_res,
                "stray_overview_tags": stray_tags,
            }
        )

    return {
        "target": str(target),
        "checker": checker,
        "summary": {
            "files_checked": len(files),
            "failed_files": failed_files,
            "stray_overview_tags": stray_tag_count,
            "ok": failed_files == 0 and stray_tag_count == 0,
        },
        "files": results,
    }


def format_human_report(report: dict[str, object]) -> str:
    """Format a concise human-readable summary of validation results."""
    lines: list[str] = []
    for entry in report["files"]:
        if entry["ok"]:
            continue
        lines.append(f"FAIL {entry['path']}")
        mermaid_res = entry["mermaid"]
        for diag in mermaid_res["failed_diagrams"]:
            msg = "; ".join(diag["messages"]) if diag["messages"] else diag["status"]
            lines.append(f"  mermaid line {diag['line']} (diagram {diag['index']}): {msg}")
        for err in mermaid_res["errors"]:
            lines.append(f"  checker error: {err}")
        for hit in entry["stray_overview_tags"]:
            lines.append(f"  stray tag line {hit['line']}: {hit['tag']}")

    summary = report["summary"]
    status = "PASS" if summary["ok"] else "FAIL"
    lines.append(
        f"{status}: checked {summary['files_checked']} file(s), "
        f"failed_files={summary['failed_files']}, "
        f"stray_overview_tags={summary['stray_overview_tags']}"
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate generated wiki Markdown files via docserve-check and scan for stray <OVERVIEW> tags."
    )
    parser.add_argument("target", type=Path, help="Markdown file or wiki directory to validate")
    parser.add_argument("--checker", default="docserve-check", help="Mermaid checker executable (default: docserve-check)")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = inspect_target(args.target, args.checker)
    except OSError as exc:
        if args.json:
            print(json.dumps({"error": str(exc), "summary": {"ok": False}}, ensure_ascii=False, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_human_report(report))

    return 0 if report["summary"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
