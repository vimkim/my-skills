# Five-skill migration

`vimkim/my-skills` is the authoritative source for the five skills migrated from `vimkim/my-cubrid-skills`: `gh-pr-comments-all`, `resolve-greptile-comments`, `markdown-write`, `question-socratically`, and `track-work`. They use the `skills/<name>/SKILL.md` layout (with `question-socratically` later moved to `disabled-skills/question-socratically/`). Names, descriptions, resource bytes, and executable bits were preserved at import time, and ongoing maintenance happens here.

`vimkim/my-cubrid-skills` retains its remaining 18 skills, including `daily-schedule` (which invokes this collection's `track-work`) and `my-cubrid-skills-create`. `gh-pr-comments-all` continues to reference `resolve-greptile-comments` by its unchanged invocation name.

## Provenance

All ten imported files came from [vimkim/my-cubrid-skills at 795015e](https://github.com/vimkim/my-cubrid-skills/tree/795015e). [The provenance manifest](migration-provenance.json) records the source revision, original paths, SHA-256 digests, and executable bits. The source repository declares **MIT** in its README, and this collection retains that declaration. No separate `LICENSE`, `COPYING`, `NOTICE`, per-file copyright header, or third-party attribution file existed among the imported sources.

The original commit author is Daehyun Kim. The introduction commits in `vimkim/my-cubrid-skills` are `0da3791` (`gh-pr-comments-all`), `db709eb` (`resolve-greptile-comments`), `e491869` (`markdown-write`), `792a77d` (`question-socratically`), and `8072a1d` (`track-work`), followed by preserved resource and workflow updates `4820daf` and `ad163a3`.

The destination import snapshot in this repository is commit [`8a2fe861b7cba354684eb3e3095f1ad83961af24`](https://github.com/vimkim/my-skills/commit/8a2fe861b7cba354684eb3e3095f1ad83961af24). `tests/test_migration_inventory.py` pins that commit to verify the original ten-file inventory, SHA-256 digests, and executable bits directly from Git history, and separately verifies the current maintained inventory (allowing later updates such as `37876e6`, the `markdown-write` script rename, and disabling `question-socratically`). Keep historical fingerprints unchanged; update only the current-inventory mapping when an intentional resource change occurs.

## Coordinated sequence

1. Both collections adopt the ownership-aware sync engine (`scripts/sync_skills.py` here and the byte-identical vendored copy at `tools/sync_skills.py` in `vimkim/my-cubrid-skills`) along with the explicit five-skill transfer policy in `collection-sync.json`.
2. Copy the complete source skills into `vimkim/my-skills` while the original files still exist, auditing resource paths so every skill resolves files relative to its own installed directory.
3. Verify installation, executable bits, both agent layouts, and explicit ownership transfer in disposable homes under both processing orders (old-first and new-first).
4. Remove the five original directories from `vimkim/my-cubrid-skills` only after destination verification passes, updating its inventory and cross-collection references.
5. Repeat dry-run and sync checks, exercise conflict and edit protection, and run the consumer verification recorded in [ticket #6 verification](verification/ticket-6.md).

## Reproducible verification

`just test` requires a Git checkout containing import commit `8a2fe861b7cba354684eb3e3095f1ad83961af24` (full clones and their worktrees work offline; shallow clones must run `git fetch --unshallow` first). Source archives lack Git history and fail the provenance test explicitly rather than skipping it. Runtime skill usage does not depend on this test data.

Run the full verification suite against a local `vimkim/my-cubrid-skills` checkout:

```sh
just test
python3 tests/check_migration.py /absolute/path/to/my-cubrid-skills
python3 tests/check_migration.py /absolute/path/to/my-cubrid-skills --real
python3 tests/check_vendored_sync.py /absolute/path/to/my-cubrid-skills
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/markdown-write/tests -v
node --check skills/markdown-write/scripts/check_mermaid_blocks.mjs
```

`tests/check_migration.py` reconstructs pre-transfer fixtures inside isolated temporary repositories and homes, testing state files, local-source metadata, and GitHub-source metadata in both collection orders. `--real` runs the transfer and pre-transfer conflict scenarios against pinned `skills@1.7.0` (or `SKILLS_REAL_INSTALLER` when set) with contained caches and config paths. All scenarios verify exact file bytes, executable bits, agent symlinks, install-before-prune ordering, edit protection, third-party conflict preservation, dry-run immutability, and repeat-sync convergence.
