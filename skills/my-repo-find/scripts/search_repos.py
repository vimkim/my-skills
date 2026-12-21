#!/usr/bin/env python3
"""Multi-forge open-source repository search and health inspection CLI.

Uses only the Python 3 standard library plus the local `gh` CLI for GitHub
search and public REST APIs for GitLab, Codeberg, ecosyste.ms, and deps.dev.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

USER_AGENT = "my-repo-find/1.0 (+https://github.com/vimkim/my-skills)"
VALID_SOURCES = ("github", "gitlab", "codeberg")
DEPS_DEV_HOSTS = frozenset({"github.com", "gitlab.com", "bitbucket.org"})


def canonical_url(url: str) -> str:
    """Normalize a repository URL for deduplication."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    if not parsed.scheme or not parsed.netloc:
        return raw.rstrip("/").lower()
    path = parsed.path.rstrip("/")
    if path.lower().endswith(".git"):
        path = path[:-4]
    return f"https://{parsed.netloc.lower()}{path.lower()}"


def parse_target(target: str) -> tuple[str, str, str, str]:
    """Parse a repo URL or GitHub owner/repo shorthand.

    Returns (host, full_name, canonical_https_url, forge_label).
    """
    raw = (target or "").strip()
    if not raw:
        raise ValueError("Empty repository target")

    if raw.startswith(("http://", "https://")):
        parsed = urlparse(raw)
        host = parsed.netloc.lower()
        path = parsed.path.strip("/")
        if path.lower().endswith(".git"):
            path = path[:-4]
        parts = [p for p in path.split("/") if p]
        if not host or len(parts) < 2:
            raise ValueError(f"Invalid repository URL: {target}")
        full_name = "/".join(parts)
        norm_url = f"https://{host}/{full_name}"
        return host, full_name, norm_url, host_to_forge(host)

    # Shorthand: github.com/owner/repo or owner/repo
    cleaned = raw.strip("/")
    if cleaned.lower().endswith(".git"):
        cleaned = cleaned[:-4]
    parts = [p for p in cleaned.split("/") if p]
    if len(parts) >= 3 and "." in parts[0]:
        host = parts[0].lower()
        full_name = "/".join(parts[1:])
        norm_url = f"https://{host}/{full_name}"
        return host, full_name, norm_url, host_to_forge(host)

    if len(parts) == 2 and all(re.match(r"^[A-Za-z0-9_.-]+$", p) for p in parts):
        host = "github.com"
        full_name = f"{parts[0]}/{parts[1]}"
        norm_url = f"https://{host}/{full_name}"
        return host, full_name, norm_url, "github"

    raise ValueError(
        f"Unrecognized repository target '{target}' "
        "(expected owner/repo or https://<host>/<owner>/<repo>)"
    )


def host_to_forge(host: str) -> str:
    h = host.lower()
    if h == "github.com":
        return "github"
    if h == "gitlab.com":
        return "gitlab"
    if h == "codeberg.org":
        return "codeberg"
    return h


def date_prefix(value: str | None) -> str:
    """Return YYYY-MM-DD portion of an ISO timestamp, or empty string."""
    if not value:
        return ""
    s = str(value).strip()
    return s[:10] if len(s) >= 10 else s


def http_get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Any:
    req_headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = Request(url, headers=req_headers, method="GET")
    with urlopen(req, timeout=timeout) as resp:
        data = resp.read().decode("utf-8", errors="replace")
    return json.loads(data)


def extract_license(raw_license: Any) -> str | None:
    if raw_license is None:
        return None
    if isinstance(raw_license, str):
        val = raw_license.strip()
        return val or None
    if isinstance(raw_license, dict):
        for key in ("spdx_id", "key", "name"):
            val = raw_license.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def normalize_github_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "forge": "github",
        "full_name": item.get("fullName") or "",
        "url": item.get("url") or "",
        "description": (item.get("description") or "").strip(),
        "language": item.get("language") or None,
        "stars": int(item.get("stargazersCount") or 0),
        "pushed_at": item.get("pushedAt") or item.get("updatedAt") or None,
        "license": extract_license(item.get("license")),
        "archived": bool(item.get("isArchived")),
        "topics": list(item.get("topics") or []),
    }


def normalize_gitlab_item(item: dict[str, Any]) -> dict[str, Any]:
    # Unauthenticated GitLab responses return archived: null and omit license.
    return {
        "forge": "gitlab",
        "full_name": item.get("path_with_namespace") or item.get("name_with_namespace") or "",
        "url": item.get("web_url") or "",
        "description": (item.get("description") or "").strip(),
        "language": None,
        "stars": int(item.get("star_count") or 0),
        "pushed_at": item.get("last_activity_at") or item.get("updated_at") or None,
        "license": extract_license(item.get("license")),
        "archived": bool(item.get("archived")),
        "topics": list(item.get("topics") or item.get("tag_list") or []),
    }


def normalize_codeberg_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "forge": "codeberg",
        "full_name": item.get("full_name") or "",
        "url": item.get("html_url") or "",
        "description": (item.get("description") or "").strip(),
        "language": item.get("language") or None,
        "stars": int(item.get("stars_count") or 0),
        "pushed_at": item.get("updated_at") or None,
        "license": extract_license(item.get("license")),
        "archived": bool(item.get("archived")),
        "topics": list(item.get("topics") or []),
    }


def search_github(
    query: str,
    *,
    limit: int,
    language: str | None,
    topic: str | None,
    min_stars: int,
    pushed_after: str | None,
    include_archived: bool,
    sort: str,
    timeout: float,
) -> tuple[list[dict[str, Any]], list[str]]:
    if shutil.which("gh") is None:
        return [], ["github: `gh` CLI not found on PATH"]

    cmd = [
        "gh",
        "search",
        "repos",
        query,
        "--limit",
        str(limit),
        "--sort",
        "updated" if sort == "updated" else "stars",
        "--json",
        "fullName,url,description,language,stargazersCount,pushedAt,updatedAt,license,isArchived",
    ]
    if language:
        cmd.extend(["--language", language])
    if topic:
        cmd.extend(["--topic", topic])
    if min_stars > 0:
        cmd.extend(["--stars", f">={min_stars}"])
    if pushed_after:
        cmd.extend(["--updated", f">={pushed_after}"])
    if not include_archived:
        cmd.append("--archived=false")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return [], [f"github: {exc}"]

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        first_line = err.splitlines()[0] if err else f"exit {proc.returncode}"
        return [], [f"github: {first_line}"]

    # `gh search repos` writes "Working..." to stderr; parse stdout only.
    try:
        payload = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        return [], [f"github: failed to parse JSON output ({exc})"]

    if not isinstance(payload, list):
        return [], ["github: unexpected JSON payload (expected list)"]

    return [normalize_github_item(item) for item in payload if isinstance(item, dict)], []


def search_gitlab(
    query: str,
    *,
    limit: int,
    timeout: float,
) -> tuple[list[dict[str, Any]], list[str]]:
    params = urlencode(
        {
            "search": query,
            "visibility": "public",
            "order_by": "star_count",
            "sort": "desc",
            "per_page": str(limit),
        }
    )
    url = f"https://gitlab.com/api/v4/projects?{params}"
    headers: dict[str, str] = {}
    token = os.environ.get("GITLAB_TOKEN")
    if token:
        headers["PRIVATE-TOKEN"] = token

    try:
        payload = http_get_json(url, headers=headers, timeout=timeout)
    except HTTPError as exc:
        return [], [f"gitlab: HTTP {exc.code} ({exc.reason})"]
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return [], [f"gitlab: {exc}"]

    if not isinstance(payload, list):
        return [], ["gitlab: unexpected JSON payload (expected list)"]

    return [normalize_gitlab_item(item) for item in payload if isinstance(item, dict)], []


def search_codeberg(
    query: str,
    *,
    limit: int,
    timeout: float,
) -> tuple[list[dict[str, Any]], list[str]]:
    params = urlencode(
        {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "limit": str(limit),
        }
    )
    url = f"https://codeberg.org/api/v1/repos/search?{params}"
    headers: dict[str, str] = {}
    token = os.environ.get("CODEBERG_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"

    try:
        payload = http_get_json(url, headers=headers, timeout=timeout)
    except HTTPError as exc:
        if exc.code == 429:
            return [], [
                "codeberg: HTTP 429 (rate limited; set CODEBERG_TOKEN or omit codeberg)"
            ]
        return [], [f"codeberg: HTTP {exc.code} ({exc.reason})"]
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return [], [f"codeberg: {exc}"]

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list):
        return [], ["codeberg: unexpected JSON payload (missing data list)"]

    return [normalize_codeberg_item(item) for item in data if isinstance(item, dict)], []


def apply_filters_and_sort(
    items: list[dict[str, Any]],
    *,
    language: str | None = None,
    topic: str | None = None,
    min_stars: int = 0,
    pushed_after: str | None = None,
    include_archived: bool = False,
    sort: str = "stars",
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    kept: list[dict[str, Any]] = []
    lang_lc = language.lower() if language else None
    topic_lc = topic.lower() if topic else None

    for item in items:
        key = canonical_url(item.get("url") or "")
        if not key:
            key = f"{item.get('forge', '')}:{(item.get('full_name') or '').lower()}"
        if key in seen:
            continue

        if not include_archived and item.get("archived"):
            continue
        if int(item.get("stars") or 0) < min_stars:
            continue
        if pushed_after:
            item_date = date_prefix(item.get("pushed_at"))
            if not item_date or item_date < pushed_after:
                continue
        if lang_lc and item.get("language"):
            if str(item["language"]).lower() != lang_lc:
                continue
        if topic_lc and item.get("forge") != "github":
            item_topics = [str(t).lower() for t in (item.get("topics") or [])]
            if topic_lc not in item_topics:
                continue

        seen.add(key)
        kept.append(item)

    if sort == "updated":
        kept.sort(
            key=lambda x: (date_prefix(x.get("pushed_at")), int(x.get("stars") or 0)),
            reverse=True,
        )
    else:
        kept.sort(
            key=lambda x: (int(x.get("stars") or 0), date_prefix(x.get("pushed_at"))),
            reverse=True,
        )
    return kept


def run_search(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    raw_sources = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
    invalid = [s for s in raw_sources if s not in VALID_SOURCES]
    if invalid:
        raise ValueError(
            f"Unsupported source(s): {', '.join(invalid)} "
            f"(choose from: {', '.join(VALID_SOURCES)})"
        )
    if not raw_sources:
        raise ValueError("At least one source must be specified")

    items: list[dict[str, Any]] = []
    warnings: list[str] = []

    def _run_one(src: str) -> tuple[list[dict[str, Any]], list[str]]:
        if src == "github":
            return search_github(
                args.query,
                limit=args.limit,
                language=args.language,
                topic=args.topic,
                min_stars=args.min_stars,
                pushed_after=args.pushed_after,
                include_archived=args.include_archived,
                sort=args.sort,
                timeout=args.timeout,
            )
        if src == "gitlab":
            return search_gitlab(args.query, limit=args.limit, timeout=args.timeout)
        return search_codeberg(args.query, limit=args.limit, timeout=args.timeout)

    with ThreadPoolExecutor(max_workers=len(raw_sources)) as pool:
        for res_items, res_warnings in pool.map(_run_one, raw_sources):
            items.extend(res_items)
            warnings.extend(res_warnings)

    results = apply_filters_and_sort(
        items,
        language=args.language,
        topic=args.topic,
        min_stars=args.min_stars,
        pushed_after=args.pushed_after,
        include_archived=args.include_archived,
        sort=args.sort,
    )
    return {"query": args.query, "results": results, "warnings": warnings}, 0


def inspect_target(target: str, *, timeout: float) -> tuple[dict[str, Any], list[str]]:
    host, full_name, norm_url, forge = parse_target(target)
    warnings: list[str] = []

    eco: dict[str, Any] = {}
    eco_url = (
        "https://repos.ecosyste.ms/api/v1/repositories/lookup?"
        + urlencode({"url": norm_url})
    )
    try:
        data = http_get_json(eco_url, timeout=timeout)
        if isinstance(data, dict):
            eco = data
    except HTTPError as exc:
        warnings.append(f"ecosyste.ms ({full_name}): HTTP {exc.code} ({exc.reason})")
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        warnings.append(f"ecosyste.ms ({full_name}): {exc}")

    deps: dict[str, Any] = {}
    if host in DEPS_DEV_HOSTS:
        project_id = quote(f"{host}/{full_name}", safe="")
        deps_url = f"https://api.deps.dev/v3/projects/{project_id}"
        try:
            data = http_get_json(deps_url, timeout=timeout)
            if isinstance(data, dict):
                deps = data
        except HTTPError as exc:
            warnings.append(f"deps.dev ({full_name}): HTTP {exc.code} ({exc.reason})")
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            warnings.append(f"deps.dev ({full_name}): {exc}")

    scorecard = deps.get("scorecard") if isinstance(deps.get("scorecard"), dict) else {}
    stars = eco.get("stargazers_count")
    if stars is None:
        stars = deps.get("starsCount")

    item = {
        "full_name": eco.get("full_name") or full_name,
        "forge": forge,
        "url": norm_url,
        "description": (eco.get("description") or "").strip(),
        "language": eco.get("language") or None,
        "stars": int(stars) if stars is not None else None,
        "pushed_at": eco.get("pushed_at") or None,
        "license": extract_license(eco.get("license")) or extract_license(deps.get("license")),
        "archived": eco.get("archived") if eco else None,
        "latest_release_tag": eco.get("latest_release_tag") or None,
        "open_issues_count": deps.get("openIssuesCount"),
        "scorecard_score": scorecard.get("overallScore"),
        "scorecard_date": date_prefix(scorecard.get("date")) or None,
        "topics": list(eco.get("topics") or []),
    }
    return item, warnings


def run_inspect(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    items: list[dict[str, Any]] = []
    warnings: list[str] = []

    def _safe_inspect(t: str) -> tuple[dict[str, Any] | None, list[str]]:
        try:
            return inspect_target(t, timeout=args.timeout)
        except ValueError as exc:
            return None, [str(exc)]

    max_workers = max(1, min(4, len(args.targets)))
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for item, warns in pool.map(_safe_inspect, args.targets):
            if item is not None:
                items.append(item)
            warnings.extend(warns)

    return {"items": items, "warnings": warnings}, 0


def md_cell(value: Any, max_len: int | None = None) -> str:
    text = "-" if value is None or value == "" else str(value)
    text = re.sub(r"\s+", " ", text).strip()
    if max_len and len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def format_search_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    results = payload.get("results") or []
    warnings = payload.get("warnings") or []

    if not results:
        lines.append(f"No repositories found for `{payload.get('query', '')}`.")
    else:
        lines.append("| Repo | Forge | Lang | Stars | Last Push | License | Archived | Description |")
        lines.append("| --- | --- | --- | ---: | --- | --- | --- | --- |")
        for r in results:
            name = r.get("full_name") or r.get("url") or "-"
            repo_link = f"[{md_cell(name)}]({r['url']})" if r.get("url") else md_cell(name)
            lines.append(
                "| {repo} | {forge} | {lang} | {stars} | {push} | {lic} | {arch} | {desc} |".format(
                    repo=repo_link,
                    forge=md_cell(r.get("forge")),
                    lang=md_cell(r.get("language")),
                    stars=f"{int(r.get('stars') or 0):,}",
                    push=md_cell(date_prefix(r.get("pushed_at"))),
                    lic=md_cell(r.get("license")),
                    arch="yes" if r.get("archived") else "no",
                    desc=md_cell(r.get("description"), max_len=80),
                )
            )

    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for w in warnings:
            lines.append(f"- {w}")
    return "\n".join(lines)


def format_inspect_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    items = payload.get("items") or []
    warnings = payload.get("warnings") or []

    if not items:
        lines.append("No repositories inspected.")
    else:
        lines.append(
            "| Repo | Forge | Lang | Stars | Last Push | License | Scorecard | Archived | Latest Tag | Topics |"
        )
        lines.append("| --- | --- | --- | ---: | --- | --- | ---: | --- | --- | --- |")
        for r in items:
            name = r.get("full_name") or r.get("url") or "-"
            repo_link = f"[{md_cell(name)}]({r['url']})" if r.get("url") else md_cell(name)
            stars = f"{int(r['stars']):,}" if r.get("stars") is not None else "-"
            score = (
                f"{r['scorecard_score']:.1f}"
                if isinstance(r.get("scorecard_score"), (int, float))
                else "-"
            )
            archived = (
                "-" if r.get("archived") is None else ("yes" if r["archived"] else "no")
            )
            topics = ", ".join((r.get("topics") or [])[:4])
            lines.append(
                "| {repo} | {forge} | {lang} | {stars} | {push} | {lic} | {score} | {arch} | {tag} | {topics} |".format(
                    repo=repo_link,
                    forge=md_cell(r.get("forge")),
                    lang=md_cell(r.get("language")),
                    stars=stars,
                    push=md_cell(date_prefix(r.get("pushed_at"))),
                    lic=md_cell(r.get("license")),
                    score=score,
                    arch=archived,
                    tag=md_cell(r.get("latest_release_tag")),
                    topics=md_cell(topics, max_len=40),
                )
            )

    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for w in warnings:
            lines.append(f"- {w}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="search_repos.py",
        description="Search GitHub/GitLab/Codeberg repos and inspect health via ecosyste.ms + deps.dev.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search repositories across forges.")
    p_search.add_argument("query", help="Search keywords.")
    p_search.add_argument(
        "--sources",
        default="github,gitlab,codeberg",
        help="Comma-separated sources: github,gitlab,codeberg (default: all).",
    )
    p_search.add_argument("--language", default=None, help="Filter by programming language.")
    p_search.add_argument("--topic", default=None, help="Filter by repository topic.")
    p_search.add_argument("--min-stars", type=int, default=0, help="Minimum star count.")
    p_search.add_argument(
        "--pushed-after", default=None, help="Keep repos active on/after YYYY-MM-DD."
    )
    p_search.add_argument(
        "--include-archived", action="store_true", help="Include archived repositories."
    )
    p_search.add_argument("--limit", type=int, default=10, help="Max results per source.")
    p_search.add_argument(
        "--sort", choices=("stars", "updated"), default="stars", help="Sort order."
    )
    p_search.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    p_search.add_argument(
        "--timeout", type=float, default=15.0, help="Per-request timeout in seconds."
    )

    p_inspect = sub.add_parser(
        "inspect", help="Inspect repository health via ecosyste.ms and deps.dev."
    )
    p_inspect.add_argument(
        "targets",
        nargs="+",
        help="Repository URLs or GitHub owner/repo shorthands.",
    )
    p_inspect.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    p_inspect.add_argument(
        "--timeout", type=float, default=15.0, help="Per-request timeout in seconds."
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "search":
            payload, code = run_search(args)
            if args.format == "json":
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            else:
                print(format_search_markdown(payload))
            return code

        payload, code = run_inspect(args)
        if args.format == "json":
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(format_inspect_markdown(payload))
        return code
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
