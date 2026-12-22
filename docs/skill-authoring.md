# Skill authoring guide

This repository is the editable source for every skill listed in [README.md](../README.md). Installed copies under `~/.agents/skills/` and `~/.claude/skills/` are generated outputs; edit files under `skills/<name>/` and sync from here.

## Skill directory rules

`scripts/sync_skills.py` validates every skill directory during `just sync` and `just sync-dry-run` (fail-closed):

- Location: `skills/<name>/SKILL.md` (`skills/.gitkeep` preserves an intentionally empty container).
- Directory name: lowercase ASCII letters, digits, and hyphens matching `^[a-z0-9][a-z0-9-]*$`.
- YAML frontmatter in `SKILL.md`: starts with `---` and declares `name` matching the directory name plus a nonempty `description`.
- Resources: supporting files live inside `skills/<name>/` (commonly `scripts/`, `assets/`, `references/`, `agents/openai.yaml`, or `tests/`). Symlinks and special files inside `skills/` are rejected.
- Permissions: preserve executable bits (`chmod +x`) on scripts meant to run directly; `sync` hashes file permissions as part of each skill's fingerprint.

## Skill-specific notes and dependencies

- `markdown-write`: ships its own validator, legacy Mermaid wrapper, unit tests, and `agents/openai.yaml`. Mermaid checks default to `docserve-check mermaid <file.md> --json`. Add `--render` only when the user asks for rendering verification, and install optional checker support explicitly via the [docserve Mermaid checks guide](https://github.com/vimkim/docserve/blob/main/docs/guide.md#mermaid-checks). Validation never downloads dependencies.
- `handoff-implement-spec`: reads the [orchestrator handoff template](../skills/handoff-implement-spec/assets/orchestrator-handoff.md) after `to-spec` and `to-tickets`. Generating the handoff does not start implementation.
- `track-work`: ships `agents/openai.yaml` and calls `work-tracker` on `PATH` against its configured ledger (install `work-tracker` from its source repository with `just install` when unavailable).
- English documentation skills use `asd-ste100` where appropriate when installed.

## Aliases and disabled skills

- **Command aliases**: `cc` and `cg` mirror `close-gate`, and `musk` mirrors `decide`. `tests/test_skill_aliases.py` verifies that each alias body stays identical to its target skill. Update both files in one commit whenever changing `close-gate` or `decide`.
- **Disabled skills**: moving a skill directory to `disabled-skills/<name>/` keeps its history and resources in Git without installing it during `just sync`. `question-socratically` currently stays in `disabled-skills/question-socratically/`.

## Vendored sync engine in `vimkim/my-cubrid-skills`

`vimkim/my-skills` holds the authoritative copy of `scripts/sync_skills.py`. `vimkim/my-cubrid-skills` vendors an identical copy at `tools/sync_skills.py` so both repositories can sync without cross-importing unpublished code.

When changing `scripts/sync_skills.py`, update `tools/sync_skills.py` in `vimkim/my-cubrid-skills` to match and verify both entry points:

```sh
python3 tests/check_vendored_sync.py /absolute/path/to/my-cubrid-skills
```

## Running tests and rebuilding README diagrams

```sh
just test
python3 tests/real_smoke.py
just readme-diagrams
```

- `just test`: runs the full `unittest` suite under `tests/`. The provenance test inspects import commit `8a2fe861b7cba354684eb3e3095f1ad83961af24` in local Git history, so shallow clones must run `git fetch --unshallow` first.
- `python3 tests/real_smoke.py`: exercises first install, updates, resource copies, both agent layouts, and repeat idempotence against real `skills@1.7.0` inside a temporary home and disposable npm cache. Set `SKILLS_REAL_INSTALLER='["node","/absolute/path/to/skills/bin/cli.mjs"]'` to reuse a local inspected CLI without modifying it.
- `just readme-diagrams`: validates `assets/readme/source/how-it-works.json` with Archify against `--repo-root .` and exports `assets/readme/how-it-works-light.svg` and `assets/readme/how-it-works-dark.svg`. Override the Archify skill directory with `ARCHIFY=/path/to/archify`.
