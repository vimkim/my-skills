# Local sync guide

Use `just sync` to reconcile a local `vimkim/my-skills` checkout with the globally installed copies for Claude Code and Codex. Unlike a raw `skills add` call, `sync_skills.py` tracks ownership per collection, protects edited or manual installations, stages installs in a disposable home before touching live directories, and backs up obsolete owned skills before pruning them.

## Requirements

- OS: Linux or Windows
- Python: **3.12+** (standard library only; tested on Python 3.12 and 3.14.6)
- Tools: Git, `just`, and Node **22.20+** with npm/npx (real installer smoke tested on Node 25.8.0; installer pinned to `skills@1.7.0`)

Set `SKILLS_SYNC_PYTHON` to override the Python executable. On Windows, `justfile` runs `powershell.exe` (no `sh` needed), defaults to `python`, and creates NTFS directory junctions for Claude Code links without requiring Administrator privileges or Developer Mode.

Verify `node --version` and `npx --version` resolve on `PATH` before syncing. If Node is managed through `mise` or another shim manager, install the configured Node runtime first (for example `mise install node`) so the `node` and `npx` shims execute cleanly; `sync_skills.py` preserves `MISE_DATA_DIR` and `MISE_CONFIG_DIR` inside its temporary staging home.

## Commands and exit codes

```sh
just sync-dry-run
just sync
just list
just remove skill-name
just sync --config /absolute/path/to/collection-sync.json
```

- `just sync-dry-run`: previews additions, updates, unchanged skills, transfers, conflicts, and pruning candidates without modifying the checkout, installed copies, ownership state, or recovery files.
- `just sync`: reconciles current checkout contents against installed skills. It does **not** fetch or pull Git updates; update your checkout separately.
- `just list`: shows global skills installed for Claude Code and Codex across all collections. It may populate the npm cache, but it does not install skills. Discover this local checkout separately with `npx --yes skills@1.7.0 add . --list`.
- `just remove skill-name`: calls `skills@1.7.0 remove` globally for both agents regardless of collection ownership. It creates no recovery snapshot, and the next `just sync` recreates the skill if it still exists in `skills/`. There is no third-party update recipe.

Exit status codes (`just` propagates them):

| Code | Meaning |
|---|---|
| `0` | Complete success, including an intentionally empty collection (`skills/.gitkeep`) |
| `2` | Conflicts, skipped skills, unknown peer evidence, or skipped removals occurred while independent eligible work completed |
| `1` | Configuration, scan, installer, or verification failure |

## Installed layout

`sync_skills.py` manages two agent targets and honors standard directory overrides:

- Canonical store (Codex): `~/.agents/skills/<name>`
- Claude Code link: `~/.claude/skills/<name>` pointing to `~/.agents/skills/<name>`
- Supported overrides: `CLAUDE_CONFIG_DIR`, `CODEX_HOME` (checked for legacy shadow copies), and `XDG_STATE_HOME`

Managed parent directories must not be symlinks.

## Ownership tracking and GitHub-to-local handoff

The upstream `skills@1.7.0` CLI stores remote install metadata in `~/.agents/.skill-lock.json`, but it writes no lock entry for local-path installs. Collection sync closes that gap with `~/.local/state/skill-collections/state.json`, recording the owning collection, source path, and a SHA-256 content and executable-bit fingerprint only after verification succeeds. Historical Git membership alone never proves current ownership.

When switching from a remote GitHub install (`npx skills add vimkim/my-skills ...`) to local `just sync`:

1. Run `just sync-dry-run` first.
2. If the installer lock identifies `vimkim/my-skills` and every installed file, executable bit, and link matches the current checkout byte-for-byte, `sync` adopts ownership and removes only that skill's superseded installer lock record.
3. An older or modified GitHub copy cannot prove local edits are absent, so `sync` treats it as a protected conflict and skips it.
4. Direct local-path installs created manually with `skills@1.7.0` lack lock metadata and stay protected as manual installations, even when their bytes match this checkout.

Upstream [PR #2301](https://github.com/vercel-labs/skills/pull/2301) adds automatic lock entries for local-path installs, which is not included in `skills@1.7.0` (see [local install ownership research](verification/local-install-ownership.md)). When a newer or custom installer writes matching local-source entries during staging, `sync` prints a deprecation warning for the manual ownership-bootstrap workaround. Dry runs and no-op syncs do not invoke the installer and do not trigger this check. Collection sync still keeps `state.json` for edit protection, approved migrations, and recoverable pruning.

## Staging, verification, and rollback

1. `sync` acquires an advisory lock on the user's home directory (`fcntl.flock` on Unix, named mutex on Windows) so concurrent collection syncs serialize cleanly. Do not edit installed skills or run another installer while `sync` runs.
2. Eligible skills are installed into a temporary home via `skills@1.7.0` subprocess calls (no shell evaluation). Set `SKILLS_SYNC_INSTALLER` to a JSON argument list to use an inspected local CLI binary or test substitute.
3. `sync` compares every file and executable bit between `skills/<name>/` and the staged copy (ignoring `__pycache__` directories, which the installer drops) and verifies the Claude link.
4. Before promoting staged files, `sync` rechecks source files, peer collections, ownership state, and live installations. If any input changed mid-run, it aborts without modifying live directories.
5. During promotion, `sync` keeps temporary backups and rolls back targeted skill files and metadata on ordinary I/O errors. Abrupt process termination or power loss during promotion is not crash-recoverable.

## Resolving conflicts

`sync` reports a conflict and skips the affected skill while still syncing independent eligible skills whenever it finds:

- A Codex legacy copy in `$CODEX_HOME/skills/<name>` shadowing `~/.agents/skills/<name>`
- An unexpected directory, broken link, or missing link in `~/.claude/skills/<name>`
- Edited files inside `~/.agents/skills/<name>` whose fingerprint differs from `state.json`
- A manual installation or third-party owner

To resolve a conflict:

1. Inspect the installed copy under `~/.agents/skills/<name>` (and `~/.claude/skills/<name>` if applicable).
2. Copy any edits you want to keep back into `skills/<name>/` in this repository, or save a separate backup.
3. Remove the conflicting installation with `just remove <name>` (or delete the conflicting directory after reviewing it).
4. Run `just sync-dry-run` and then `just sync`.

Do not fabricate `state.json` entries or delete metadata merely to bypass conflict checks.

## Multi-collection peers, pruning, and recovery

`collection-sync.json` lists configured sibling collections: `vimkim/my-skills` (`.`) and `vimkim/my-cubrid-skills` (`../my-cubrid-skills`). Topic worktrees or non-sibling checkouts can pass `just sync --config /absolute/path/config.json` with the same collection identities and absolute paths.

**Standalone checkout (without `../my-cubrid-skills`)**: When only `vimkim/my-skills` is cloned on a machine, `just sync` and `just sync-dry-run` print `skipped peer evidence: vimkim/my-cubrid-skills: ...` and exit with status `2` (which `just` reports as a recipe error). This is expected: all eligible additions and updates in `my-skills` still complete normally, and only automatic pruning of obsolete skills is deferred until every configured peer is readable. Do not remove `vimkim/my-cubrid-skills` from `collection-sync.json` just to force exit code `0`; verify the result with `just sync-dry-run` (all current skills `unchanged`) and `just list`.

Pruning rules:

- Every configured peer must scan cleanly before any skill is pruned. A missing peer, identity mismatch, incomplete skill directory (missing `SKILL.md`), unreadable file, or malformed ownership state blocks pruning while independent additions and updates proceed with exit code `2`.
- Any current installation conflict in the running collection suppresses all pruning for that collection.
- Obsolete owned skills are pruned only after current installations succeed and no other configured collection supplies the skill name.
- The five approved transfers (`gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, `question-socratically`, `track-work`) move ownership from `vimkim/my-cubrid-skills` to `vimkim/my-skills` safely regardless of which collection runs `just sync` first. Arbitrary same-name collisions remain conflicts.

Before deleting any obsolete owned skill, `sync` copies it to a verified recovery directory under `~/.local/state/skill-collections/recovery/removed-*` (respecting `XDG_STATE_HOME`), saves its `state.json` and `.skill-lock.json` entries in `manifest.json`, and prints `recovery: /absolute/path`.

Restore a pruned skill with:

```sh
just sync-dry-run --restore /absolute/path/to/recovery/removed-XXXX
just sync --restore /absolute/path/to/recovery/removed-XXXX
```

Restore verifies fingerprints, refuses to overwrite any existing skill or ownership record, recreates the Claude link, and restores the saved metadata. The recovery directory stays intact afterward. Restore the skill directory under `skills/` before running a normal `just sync`, otherwise the next sync will prune it again as obsolete.

## Daily automation (`daily-update`)

On the maintainer's host, `daily-update` in `vimkim/dotfiles` fast-forwards clean, non-diverged personal collection checkouts and then runs `just sync` in each. It skips dirty, ahead, or diverged checkouts and continues independently safe work if one collection fails. See [spec #1 review](verification/spec-1-review.md) and `docs/daily-update.md` in `vimkim/dotfiles`.
