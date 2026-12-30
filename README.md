<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="my-skills: 24 general-purpose agent skills for Claude Code and Codex">
  </picture>
</p>

<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>

`vimkim/my-skills` is the editable source collection for 24 general-purpose agent skills shared across Claude Code and Codex. Each skill lives under `skills/<name>/` with a `SKILL.md` file and its supporting resources, and installs directly from GitHub or syncs safely from a local checkout.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="Workflow showing source scanning, conflict skipping, staged verification, recovery snapshots, and atomic promotion">
  </picture>
</p>

Remote users can install skills straight from GitHub with `npx skills@1.7.0 add`, which writes canonical files under `~/.agents/skills/` and links them under `~/.claude/skills/`. Locally, `just sync` drives `scripts/sync_skills.py` to lock the home directory, check fingerprints and peer collections, stage verified installs in a temporary home, back up obsolete owned skills before pruning, and skip edited or manual copies as protected conflicts.

## Quickstart

Install all skills or pick a single skill globally for Claude Code and Codex:

```sh
npx --yes skills@1.7.0 add vimkim/my-skills --list
npx --yes skills@1.7.0 add vimkim/my-skills --global --skill '*' --agent claude-code codex --yes
npx --yes skills@1.7.0 add vimkim/my-skills --global --skill vimkim-mode --agent claude-code codex --yes
```

Remote installation requires Git and Node **22.20+** (no local clone, Python, or `just` required). Both `vimkim/my-skills` and the full URL `https://github.com/vimkim/my-skills` work as sources. Once installed, invoke any skill with `/skill-name` in Claude Code or `$skill-name` in Codex; installing skill files does not provision external CLIs listed under Requirements below.

## Skills

### GitHub and code review

| Skill | Purpose | Requirements |
|---|---|---|
| `gh-pr-comments-all` | Fetch all three GitHub PR comment streams in chronological order | Authenticated `gh`, `jq`, Bash and standard shell tools |
| `resolve-greptile-comments` | Request a Greptile re-review so Greptile resolves replied threads; list the rest | Authenticated `gh` with repo permissions, Bash and standard shell tools |
| `pr-review-guide` | Write Korean PR reviewer guides with revision evidence and linked answers | Git; hosting access when available; optional separate docs repo |

### Writing, slides, and discovery

| Skill | Purpose | Requirements |
|---|---|---|
| `my-readme-preference` | Write bilingual English and Korean READMEs with demo-first CLI/Web GIF or screenshot previews, light/dark Pure SVG heroes, and Archify diagrams | `archify` and `unslop` (optional `asciinema`, `agg`, `ffmpeg`, `korean-humanizer`, `beautify-github-readme`, Playwright) |
| `markdown-write` | Write and validate Markdown for docserve | Python 3; `docserve-check` (optional Playwright/Chromium for `--render`) |
| `serve-docs` | Return direct HTTPS viewing links after creating readable documents | Access to the persistent docserve server on dev2 |
| `slidev-unslop` | Build or rework editorial Slidev decks with text export, lint, and PDF export | Node.js 22+, `@slidev/cli`, Playwright/Chromium, `pdf-lib`, optional `just` |
| `my-repo-find` | Search, inspect, and compare OSS repos across GitHub, GitLab, Codeberg, and package registries | Python 3, authenticated `gh`, network access; optional `githits` |
| `repo-wiki` | Generate, incrementally update, and validate CodeWiki v2.0 architecture wikis | Python 3.12+, `uv`, `codewiki`, `docserve-check` (optional `claude`) |

### Project setup and conventions

| Skill | Purpose | Requirements |
|---|---|---|
| `just-daemonize` | Make project services reproducible through `just` lifecycle recipes | `just`, project runtime dependencies, and host process manager |
| `gh-release` | Set up hybrid GitHub Releases (Actions + local `gh`), thin `just` recipes, and zero-build remote binary installers | `just`, authenticated `gh`, Git; optional GitHub Actions |
| `my-just-preference` | Author thin zero-argument justfiles for `just --choose` and remote `serve` defaults | `just` |
| `my-site-preference` | Build personal sites and dashboards with light default theme, One Dark mode, `/architecture`, and `/api-docs` | `just`, `uv` or site runtime, systemd user services, `archify`, `unslop`, Playwright |
| `profile-showcase` | Propose a project entry for `vimkim/vimkim` and add it after confirmation | Authenticated `gh` with push access to `vimkim/vimkim`, Git, Python 3; user-invoked only |

### Session workflow and decisions

| Skill | Purpose | Requirements |
|---|---|---|
| `track-work` | Record long-running and parallel work items in the work-tracker ledger | `work-tracker` CLI and configured ledger |
| `handoff-implement-spec` | Prepare a clean-context orchestrator handoff after `to-spec` and `to-tickets` | `implement-spec`, `tdd`, `code-review`, `track-work`, and independent agent worktrees |
| `close-gate` | Audit unpersisted bugs, unregistered issues, and live workspace state before closing a session | None; read-only git and tracker checks when present |
| `cc` | Alias of `close-gate` (`tests/test_skill_aliases.py` keeps both bodies identical) | None; user-invoked only |
| `cg` | Alias of `close-gate` (`tests/test_skill_aliases.py` keeps both bodies identical) | None; user-invoked only |
| `decide` | List decisions only the user can make, or run `close-gate` when none remain | None; user-invoked only |
| `musk` | Alias of `decide` (`tests/test_skill_aliases.py` keeps both bodies identical) | None; user-invoked only |

### Failure tracking and personal defaults

| Skill | Purpose | Requirements |
|---|---|---|
| `record-failure` | Log recurring workflow, skill, hook, or tool failures for structural follow-up | `failure-tracker` CLI and SQLite ledger |
| `improve-failures` | Triage open `failure-tracker` patterns and dispatch parallel root-cause fixes | `failure-tracker` CLI, Git worktrees, and target repo test commands |
| `vimkim-mode` | Apply personal workflow conventions, resumable handoffs, and CUBRID TC reporting | Owner's global guidance and CUBRID policy files; user-invoked only |

`question-socratically` stays disabled under `disabled-skills/question-socratically/` and is skipped by `just sync`. Five skills (`gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, `question-socratically`, and `track-work`) moved here from `vimkim/my-cubrid-skills`; see [five-skill migration](docs/migration.md).

## Local sync and documentation

If you maintain a local clone, reconcile installed copies with `just`:

```sh
just sync-dry-run
just sync
just list
just remove skill-name
just sync --restore /absolute/path/to/recovery/removed-XXXX
```

Local sync requires Linux or Windows, Python **3.12+** (standard library only), Git, `just`, and Node **22.20+**. `just sync` operates on your current checkout and never runs `git pull`. Exit codes are `0` for complete success, `2` when conflicts or missing peer collections skip part of the work, and `1` for configuration, scan, installer, or verification failures. If `../my-cubrid-skills` is not cloned alongside this repository, `just sync` still installs and updates every skill here and exits `2` only because pruning is skipped (see [docs/sync-guide.md](docs/sync-guide.md#multi-collection-peers-pruning-and-recovery)).

| Topic | Guide |
|---|---|
| Documentation index | [docs/README.md](docs/README.md) |
| Sync layout, ownership, conflicts, recovery, and `daily-update` | [docs/sync-guide.md](docs/sync-guide.md) |
| Adding, editing, disabling skills, aliases, and vendored sync checks | [docs/skill-authoring.md](docs/skill-authoring.md) |
| Five-skill migration provenance and reproducible checks | [docs/migration.md](docs/migration.md) |
| Shared collection and sync terminology | [GLOSSARY.md](GLOSSARY.md) |
| Published GitHub URL and shorthand verification | [docs/verification/ticket-6.md](docs/verification/ticket-6.md) |

## Development and license

Run the repository checks and regenerate README workflow diagrams:

```sh
just test
python3 tests/real_smoke.py
just readme-diagrams
```

`just test` inspects the import commit in local Git history, so shallow clones must run `git fetch --unshallow` first. On Windows, use `python tests/real_smoke.py` when `python3` is not mapped to Python 3.12+.

The migrated skills retain the source collection's **MIT** declaration; [migration provenance](docs/migration.md#provenance) records the original repository, commit history, authorship, and file fingerprints.
