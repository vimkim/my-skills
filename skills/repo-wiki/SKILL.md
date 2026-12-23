---
name: repo-wiki
description: Generate, incrementally update, or validate a CodeWiki v2.0 architecture wiki for a repository (large C/C++, Rust, Go, Java, or Python codebases). Use when partitioning modules with wiki-modules.toml, running codewiki generate or --update against a detached worktree, cross-checking active build boundaries, or validating generated pages with check_wiki_mermaid.py.
---

# repo-wiki

Generate, refresh, and validate a modular CodeWiki v2.0 architecture wiki for large codebases while keeping the primary repository checkout untouched.

Resolve `SKILL_DIR` to the directory containing this `SKILL.md` and run bundled Python helpers with `python3 -B`.

## Workflow

### Step 1: Scope & Partition (`wiki-modules.toml`)

Split large repositories into focused modules of roughly **15–50 files** (~15–70k LOC each) defined in `wiki-modules.toml`:
- Write explicit extension globs per module (for example `src/storage/**/*.c`, `src/storage/**/*.h`) rather than bare `.*` wildcards.
- Supply domain-specific `--instructions` tailored to each module's subsystem boundaries, concurrency rules, and data structures.
- Explicitly exclude low-value or high-token areas (unit/regression test suites, vendored third-party libraries, generated sources, build outputs).

**Done when**: every target subsystem maps to one bounded module with explicit extension globs, exclusions, and `--instructions`.

### Step 2: Install & Run CodeWiki v2.0 Cleanly

Install CodeWiki v2.0 with Python 3.12:

```bash
uv tool install --python 3.12 git+https://github.com/FSoft-AI4Code/CodeWiki.git
```

Run generation in an isolated, headless-safe environment:
- Export `CODEWIKI_NO_KEYRING=1` so headless runs skip OS keyring prompts.
- Create a temporary detached Git worktree whose **directory basename matches the repository basename** (for example `/tmp/codewiki-wt/<repo-name>`), preserving CodeWiki's graph cache filename while leaving the primary checkout untouched.
- When wrapping `claude` in a PATH shim (for example to inject flags or environment variables), guard recursion with `_REPO_WIKI_SHIM=1` and `exec` the real `claude` binary by absolute path:

```bash
#!/usr/bin/env bash
set -euo pipefail
REAL_CLAUDE="/path/to/real/claude"
if [[ "${_REPO_WIKI_SHIM:-}" == "1" ]]; then
  exec "$REAL_CLAUDE" "$@"
fi
export _REPO_WIKI_SHIM=1
exec "$REAL_CLAUDE" "$@"
```

**Done when**: target module wikis and `metadata.json` are generated cleanly from the detached worktree, and the temporary worktree is removed afterward.

### Step 3: Cross-Check Build & Dead-Code Boundaries

Static AST parsers skip compiler preprocessor guards (`#ifdef`, `#if 0`, `ENABLE_UNUSED_FUNCTION`, feature flags) and conditional targets. Before finalizing module docs or claiming a file or symbol participates in runtime execution:
- Cross-check `AGENTS.md`, `CMakeLists.txt`, `Makefile`, `Cargo.toml`, or `go.mod` for active build membership and target exclusions.
- Mark dead, legacy, or platform-gated paths explicitly as inactive or conditional when citing them.

**Done when**: every documented module boundary and call path aligns with active build targets.

### Step 4: Validate Generated Output

Validate every generated Markdown page with the bundled stdlib wrapper around `docserve-check mermaid <file> --render --json`:

```bash
python3 -B "$SKILL_DIR/scripts/check_wiki_mermaid.py" <wiki-dir>
```

The checker walks `.md` files (skipping `temp/` and hidden directories), flags failed Mermaid diagram blocks in light/dark rendering, and flags stray `<OVERVIEW>` or `</OVERVIEW>` XML tags. Fix reported diagrams or stray tags and re-run until the checker exits `0`.

**Done when**: `check_wiki_mermaid.py` reports 0 failed files and 0 stray `<OVERVIEW>` tags (exit status `0`).

### Step 5: Incremental Freshness

Keep existing wikis current without full regeneration:
1. Read `commit_id` from each module's `metadata.json`.
2. Diff upstream changes against that module's `wiki-modules.toml` file globs:

```bash
git diff --name-only <commit_id>..HEAD -- <globs>
```

3. Run `codewiki generate --update` only for modules whose matching paths changed, then re-run Step 4 on the updated wiki directory.

**Done when**: every stale module is updated to `HEAD`, unchanged modules are skipped, and `check_wiki_mermaid.py` exits `0`.
