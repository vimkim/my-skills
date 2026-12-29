---
name: gh-release
description: Set up hybrid GitHub Releases (GitHub Actions tag workflow plus local gh CLI script), thin zero-argument just recipes matching my-just-preference, and zero-build remote binary installers. Use when adding release automation, prebuilt binary/DLL publishing, or no-build installation to a repository.
---

# GitHub Release setup

Publish prebuilt release artifacts via GitHub Releases so users can install without compiling locally, while keeping maintainer workflows behind thin `just` recipes following `my-just-preference`.

## 1. Inspect build artifacts and version SSOT

Read the repository's real entry points (`Cargo.toml`, `package.json`, `pyproject.toml`, `Makefile`, `justfile`, existing install scripts, Git tags, and `.github/workflows/`).

- Identify the version source of truth (for example, `[workspace.package].version` in `Cargo.toml` or `version` in `package.json`).
- List every release artifact: individual binaries or DLLs, platform bundle archive (`.zip` / `.tar.gz`), helper scripts, and `SHA256SUMS.txt`.
- Identify target platform(s) and existing install commands (`just install`, `scripts/install.ps1`, etc.) so existing contracts are preserved.

*Done when* version SSOT, artifact list, platform target(s), and existing install script contracts are confirmed from repository evidence.

## 2. Set up hybrid release publishing

Default to a **hybrid** setup (CI-first, local fallback). Use CI-only or local-only only when explicitly requested.

### Canonical CI workflow (`.github/workflows/release.yml`)

- Trigger on `push: tags: ['v*']` and `workflow_dispatch` (optional `tag` input).
- Request minimal permissions: `permissions: contents: write`.
- On tag pushes, verify the tag matches the manifest version SSOT (without the leading `v`).
- Guard against duplicating an already-published local release: when `github.event_name == 'push'`, check whether the release for `$TAG` already has uploaded assets (e.g., `gh release view "$TAG" --json assets --jq '.assets | length'`); if populated, log a notice and exit `0` without clobbering. On `workflow_dispatch`, always build and upload with `--clobber`.
- Build and test on native runner(s) (`windows-latest`, `ubuntu-latest`, `macos-latest`), then run artifact smoke checks (such as PE export verification for Windows DLLs or `--version` for CLIs).
- Stage individual binaries/DLLs, a platform bundle archive, and `SHA256SUMS.txt` (lowercase hex `<sha256>  <filename>`, UTF-8 without BOM, LF line endings).
- Publish via `gh` using `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`: run `gh release upload "$TAG" <files> --clobber` when the release exists, or `gh release create "$TAG" <files> --title "<Name> $TAG" --generate-notes` otherwise.

### Local release script (`scripts/release.*` or `utils/release.*`)

Place the script in the repository's existing script directory (`scripts/`, `utils/`, `bin/`); create `utils/` when none exists.

- Run standalone with clear usage help and `-DryRun` / `--dry-run` support that previews version, tag, mode, and assets without mutating Git or GitHub.
- Read version from the manifest SSOT when no explicit version override is passed; normalize optional leading `v`.
- **Default mode (tag-and-push to CI)**: verify a clean working tree (unless explicitly overridden), check the tag does not already exist locally or on `origin`, run checks/tests, create an annotated tag `vX.Y.Z`, push it to `origin`, and print the Actions URL.
- **Local mode (`-Local` / `--local`)**: run checks/tests, build release artifacts locally, stage them under an ignored directory, generate the bundle archive and `SHA256SUMS.txt`, and publish via `gh release create` or `gh release upload --clobber` (supporting draft mode when useful).

*Done when* both `.github/workflows/release.yml` and the local release script handle tag-triggered CI, local fallback, dry-run previews, and duplicate-upload protection.

## 3. Expose thin `just` recipes

Follow `my-just-preference`: every public recipe body is at most three lines, takes zero required arguments (use `*args` or defaults) so it appears in `just --choose`, carries a concise `#` doc comment, and groups cleanly (e.g., `[group('release')]` and `[group('install')]`).

Standard recipe vocabulary (adapt names to existing repository conventions):

- `gh-release *args:` — validate, tag `vX.Y.Z`, and push to trigger GitHub Actions release.
- `gh-release-local *args:` — build locally and publish the GitHub Release directly via `gh`.
- `gh-release-dry-run *args:` — preview next version, tag, and assets without modifying Git or GitHub.
- `install-remote-bin *args:` — download and install prebuilt release artifact(s) without building locally. Preserve an existing `install` recipe for local build-and-install when present, and add zero-arg per-variant recipes (e.g., `install-remote-<variant>`) when the project ships multiple variants.

*Done when* every release and remote-install recipe is `<= 3` lines, zero-arg selectable in `just --choose`, and delegates logic to standalone scripts.

## 4. Provide zero-build remote installation

Ship a standalone remote installer that needs no compiler, no `git clone`, and no `just`:

- Windows: `scripts/install-release.ps1` runnable via `irm <raw-url> | iex` and via `pwsh -File scripts/install-release.ps1`.
- POSIX: `scripts/install-release.sh` runnable via `curl -fsSL <raw-url> | sh` and directly from a checkout.

Requirements:

- Default to `releases/latest/download/...` and accept an explicit version/tag (`-Tag vX.Y.Z` / `--tag vX.Y.Z`) plus environment-variable overrides for piped execution (`irm | iex` or `curl | sh`).
- Download into a unique temporary staging directory and clean it up in a `finally`/`trap` block.
- Fetch `SHA256SUMS.txt` and verify the downloaded artifact's SHA-256 hash; fail closed on missing entries or mismatches (allow an explicit opt-out flag only when needed).
- Support a `-DryRun` / `--dry-run` mode that prints resolved URLs, checksum URL, install destination, and target variant/platform.
- Handle OS-specific safety:
  - On Windows: enable TLS 1.2 on PowerShell 5.1, call `Unblock-File` to clear Mark-of-the-Web before executing or registering DLLs, and write a temporary elevated helper script inside the staging directory for `Start-Process -Verb RunAs` so elevation works even when `$PSCommandPath` is empty under `irm | iex`. Use rename-aside replacement for locked DLLs.
  - On POSIX: verify executable permissions and install to a standard user prefix (such as `~/.local/bin`) unless overridden.
- Delegate `just install-remote-bin` (and any per-variant recipes) directly to this script.

*Done when* the installer supports both piped one-liner execution and local recipe invocation, verifies SHA-256 checksums fail-closed, and cleans up temporary files.

## 5. Document and verify

Document both audiences in `README.md` (and `README.ko.md` when bilingual, keeping matching section structure):

- **Users**: zero-build one-liner (with variant/tag override example) and `just install-remote-bin` from a checkout, alongside existing local build-and-install commands.
- **Maintainers**: release workflow files and `just gh-release-dry-run`, `just gh-release`, and `just gh-release-local`.

Run safe, non-destructive verification before finishing:

1. Check script syntax/AST (e.g., PowerShell parser AST check, `sh -n`, or Python syntax check) and validate `.github/workflows/release.yml` YAML.
2. Run `just --list` and inspect `just --choose` candidates to confirm all public recipes appear and internal helpers stay hidden.
3. Run `just gh-release-dry-run`, local release dry-run, and remote installer dry-run (including a non-default variant/tag override).
4. Never create or push a real release tag or publish a GitHub Release without explicit user approval. Report that `just gh-release` / `just gh-release-local` is ready to run when the user chooses to cut a release.

*Done when* syntax, YAML, `just --choose`, and dry-run checks pass and docs match the actual scripts and recipes.
