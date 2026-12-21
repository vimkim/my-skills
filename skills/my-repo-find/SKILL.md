---
name: my-repo-find
description: Discover, verify, and compare open-source projects, libraries, and frameworks across GitHub, GitLab, Codeberg, curated lists, ecosyste.ms, and deps.dev (with optional deep-dive tools like GitHits or Context7). Use when asked to find an open-source repo, library, tool, or framework for a topic, compare alternatives, or check project health, license, and OpenSSF Scorecard. Triggers on phrases like 'find an open-source project', 'find repos for', 'compare frameworks', 'my-repo-find', '오픈소스 프로젝트 찾아줘', '깃허브/깃랩에서 찾아줘', or '프레임워크 추천/비교해줘'.
argument-hint: "<topic-or-requirements>"
---

# my-repo-find

Find active, fit-for-purpose open-source projects and frameworks using a four-stage funnel that avoids both keyword blind spots and abandoned high-star repos.

Use the bundled stdlib helper at `scripts/search_repos.py` inside this skill directory (resolve `SKILL_DIR` to the directory containing this `SKILL.md`). Always invoke it with `python3 -B` so it never creates `__pycache__` artifacts inside the skill directory.

## Workflow

### Step 1: Scope & Query Expansion

Ask clarifying questions **only** if ambiguity changes the recommendation (e.g., required language/runtime, license restrictions such as MIT/Apache vs GPL/AGPL, self-hosted app vs embeddable library). Otherwise state reasonable assumptions and proceed.

Expand the user's topic into **3–5 English search queries**:
- Standard technical terms and synonyms (e.g., `terminal file manager`, `tui file explorer`).
- Domain/ecosystem keywords and framework terms.
- One curation query (`awesome-<topic>` or `<topic> alternatives`).

### Step 2: Multi-Forge Discovery

Run `search_repos.py search` across the expanded queries:

```bash
python3 -B "$SKILL_DIR/scripts/search_repos.py" search "<query>" \
  --limit 10 --format json
```

Useful flags:
- `--sources github,gitlab,codeberg` (default: all three; drop `codeberg` if repeatedly rate-limited)
- `--language <lang>` / `--topic <topic>`
- `--min-stars <N>` / `--pushed-after YYYY-MM-DD`
- `--include-archived` (only when historical projects matter)
- `--sort stars|updated` (default: `stars`)

Environment variables (optional):
- `GITLAB_TOKEN` — authenticates GitLab API requests (`PRIVATE-TOKEN`).
- `CODEBERG_TOKEN` — avoids frequent HTTP `429` rate limits on unauthenticated Codeberg search (`Authorization: token`).

Merge and deduplicate candidates across queries before narrowing down.

### Step 3: Curated & Semantic Gap-Fill

Keyword search misses iconic projects whose names omit the topic (e.g., Caddy, Polars, Typst). Run web searches in parallel for:
- `awesome-<topic>` curated lists on GitHub.
- `libhunt.com/<owner>/<repo>` alternatives (swap `github.com` → `libhunt.com` for any top candidate).
- OpenAlternative (`openalternative.co`) or recent community comparison threads (Hacker News, Reddit, engineering blogs).

Add notable candidates from these sources into the verification pool.

### Step 4: Health & License Verification

Run `search_repos.py inspect` on the shortlisted candidate URLs (or GitHub `owner/repo` shorthands) to cross-check metadata via `repos.ecosyste.ms` and `api.deps.dev`:

```bash
python3 -B "$SKILL_DIR/scripts/search_repos.py" inspect \
  owner/repo https://gitlab.com/group/project --format markdown
```

Evaluate:
- **Activity & maintenance**: `archived`, `pushed_at`, `latest_release_tag`, `open_issues_count`.
- **License compatibility**: MIT/Apache-2.0/BSD vs GPL/AGPL/BSL/SSPL. Pay special attention to GitLab repos because GitLab's unauthenticated search API omits license info — `inspect` fills it from `ecosyste.ms`/`deps.dev`.
- **Supply-chain health**: OpenSSF Scorecard (`scorecard_score`, `scorecard_date`) when available from `deps.dev`.

Exclude archived or clearly abandoned projects unless historically important, and label them explicitly if mentioned.

### Step 5: Optional Deep Dive & Decision Output

For the top **2–3 finalists** (only when deeper technical comparison helps):
- Fetch README or latest release with `gh api repos/<owner>/<repo>/readme` or `/releases/latest`.
- If installed in the environment, optionally use `githits` (version-aware code/issue/SBOM inspection), `context7` (current library docs), or `grep.app` for real-world usage patterns.

Present the final answer concisely as a **decision matrix**, not a raw link dump:
1. Group candidates by positioning (e.g., Standard/All-in-one, Lightweight, High-performance, Rising/Alternative).
2. Include a comparison table: Repo (HTTPS link), Forge, Language, Stars, Last Push, License, Scorecard (if available), Key Strengths / Caveats.
3. End with concrete "Choose X when..." recommendations tied to the user's constraints.
4. Surface any source warnings (e.g., Codeberg HTTP `429`) transparently so gaps are visible.

## Known Failure Modes & Constraints

- **OSS Insight is shut down**: `ossinsight.io` shut down its live public API on 2026-12-04. Do **not** query it.
- **Codeberg HTTP 429**: Unauthenticated `codeberg.org/api/v1/repos/search` frequently returns `429`. The helper warns and keeps GitHub/GitLab results intact. Set `CODEBERG_TOKEN` or pass `--sources github,gitlab` when needed.
- **GitLab `archived: null` & missing license**: Unauthenticated GitLab list API returns `archived: null` (normalized to `false` by the script) and omits licenses. Always run `inspect` on GitLab finalists.
- **`gh search repos` stderr noise**: `gh` prints `Working...` to `stderr`; the helper parses `stdout` only. If `gh` is missing or unauthenticated, the helper emits a warning instead of crashing.
- **Never fabricate metrics**: Report only stars, dates, licenses, and Scorecard numbers returned by live tool output. Mark unavailable fields as `-`.
