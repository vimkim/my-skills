---
name: my-readme-preference
description: Write or rework a repository README with bilingual English and Korean versions (README.md and README.ko.md), light/dark theme-aware editorial Pure SVG hero banners, code-backed Archify diagrams, and unslop copy. Use when creating, redesigning, or updating a project README, adding a README hero banner or architecture diagram, or adapting a README to personal preferences.
---

# My README preference

Build every repository README on five pillars in order, using bilingual English and Korean files, restrained editorial unslop copy and visuals, and light/dark theme-aware Pure SVGs.

## 1. Inspect and choose a profile

Read the repository's real entry points (`README*`, `justfile`, `package.json`, `pyproject.toml`, `Cargo.toml`, `Makefile`, source tree, CLI `--help`, existing docs). State only verified commands, paths, and behaviors.

Pick one profile matching repository scope:

- **Compact** (small CLIs, single-purpose utilities, scripts, skill collections): `1200x240` hero, one Archify diagram, short quickstart, concise usage and reference.
- **Full** (services, dashboards, multi-module apps, libraries): `1200x320` hero, Archify diagram, quickstart, concrete proof (real terminal output or screenshot when available), detailed usage/configuration, and development/architecture notes.

Use these fixed defaults without asking boilerplate setup questions: whole-README scope, Pure SVG assets (use raster or GIF only when explicitly requested), plain Markdown headings and tables without shields.io badge clutter, no decorative emojis, and no third-party "README made with" attribution banners.

*Done when* profile (`Compact` or `Full`), target audience, one-sentence value, verified quickstart command, and Archify diagram type are settled from repository evidence.

## 2. Bilingual files and reading order

Maintain `README.md` (English, default) and `README.ko.md` (Korean) with matching `##` section structure and order. Skip `README.ko.md` only when the user explicitly requests a single-language README.

Place a one-click language switcher directly under the hero banner:

- In `README.md`: `<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>`
- In `README.ko.md`: `<p align="center"><a href="./README.md">English</a> · <strong>한국어</strong></p>`

Follow this reading order so a reader understands and runs the project within 30 seconds:

1. Hero banner (`<picture>` light/dark Pure SVG).
2. Language switcher + 1–2 factual sentences stating what the project does.
3. How it works: code-backed Archify SVG (`<picture>` light/dark) + 2–3 plain sentences explaining the flow so the section still reads cleanly if images fail. For web services following `my-site-preference`, link the live `/architecture` explainer here.
4. Quickstart: shortest working install and first command (prefer 3 lines or fewer; include `just --choose` when the repo follows `my-just-preference`).
5. Proof (`Full` profile only, when a real screenshot or terminal capture clarifies the result).
6. Usage and configuration: real commands, flags, or key options.
7. Development and license: tests, asset regeneration command (if any), and license.

Apply separate copy checks to each language:

- Read `~/.claude/skills/unslop/SKILL.md` (when installed) and apply its rules to `README.md`: sentence-case headings, straight quotes, active voice, concrete mechanisms, and plain words without AI filler.
- Read `korean-humanizer` (when installed) and apply it to `README.ko.md`: natural Korean with clear subjects and active verbs, free of translationese (`~을/를 통해 ~을 제공합니다`, `~에 있어`, `~됨을 보장합니다`), em dashes, curly quotes, and decorative emojis.

Share one set of assets: both files reference the exact same `assets/readme/*.svg` files and identical CLI/code blocks. Write diagram labels in concise technical English or code symbols so one light/dark asset pair serves both files without drift.

*Done when* `README.md` and `README.ko.md` link to each other at the top, share identical section order, commands, and asset paths, and pass `unslop` and `korean-humanizer` checks.

## 3. Editorial hero banner (Pure SVG, light/dark)

Read `references/svg-and-theme.md` before writing SVG. Consult `beautify-github-readme` if installed for project-native hero composition ideas while keeping this skill's unslop restraint and fixed defaults.

Author `assets/readme/hero-light.svg` and `assets/readme/hero-dark.svg` using the light and dark editorial palettes and canvas rules in `references/svg-and-theme.md`:

- Keep `slidev-unslop` visual restraint: flat surface, one accent color, 1px hairline borders, system sans + monospace typography, and clean geometric shapes without gradients, drop shadows, or decorative emojis.
- Put a project-native visual motif on the right side (a real CLI invocation, pipeline boxes, directory tree, state loop, or protocol frame) so removing the repository name keeps the hero specific to this repository.
- Match the hero's surface, border, ink, and accent tokens to the Archify diagram's light/dark exports so the README reads as one visual system.
- Embed with GitHub's `<picture>` element (`prefers-color-scheme: dark` and `light`, plus light `<img>` fallback) and descriptive `alt` text naming the project and its purpose.

*Done when* `assets/readme/hero-light.svg` and `assets/readme/hero-dark.svg` meet the SVG rules in `references/svg-and-theme.md` and are embedded via `<picture>` in both READMEs.

## 4. How it works with Archify (code-backed, light/dark)

Read `archify` and author a repository-backed native diagram matching the actual implementation:

- `workflow` or `dataflow` for CLIs, pipelines, and automation tools.
- `architecture` for servers, daemons, services, and multi-component apps.
- `lifecycle` or `sequence` for state machines, agent loops, or protocol/request handoffs.

Commit the Archify source JSON at `assets/readme/source/how-it-works.json`. Ignore disposable receipts (`assets/readme/source/*.finalize*.json`, `assets/readme/source/*.delivery.json`, and temporary `.archify/` work directories).

Generate the verified HTML and export static light/dark SVGs (replace `<archify>` with the installed `archify` skill directory):

1. Run `finalize` against `--repo-root .` into a temporary HTML file:
   ```sh
   node <archify>/bin/archify.mjs finalize <type> assets/readme/source/how-it-works.json <temp-dir>/how-it-works.html --repo-root . --quality showcase --json
   ```
2. Export light and dark static SVGs. Because `export-svg.mjs` fails when the destination file already exists (`Output already exists`), remove any existing target first or write to a temporary file and move it into place atomically:
   ```sh
   rm -f assets/readme/how-it-works-light.svg assets/readme/how-it-works-dark.svg
   node <archify>/bin/export-svg.mjs <temp-dir>/how-it-works.html assets/readme/how-it-works-light.svg light
   node <archify>/bin/export-svg.mjs <temp-dir>/how-it-works.html assets/readme/how-it-works-dark.svg dark
   ```
   - On Windows (PowerShell 5.1+), set `$env:ARCHIFY_CHROME` to an installed Chrome, Edge, or Playwright Chromium binary (for example `C:\Program Files\Google\Chrome\Application\chrome.exe`) if Archify does not detect Chrome automatically, and clear existing SVGs with `Remove-Item -LiteralPath assets\readme\how-it-works-light.svg,assets\readme\how-it-works-dark.svg -ErrorAction SilentlyContinue` before running `export-svg.mjs`.
3. Clean up `<temp-dir>` and any temporary `.archify/` work directory once both SVGs are exported.

Embed the pair via `<picture>` in the `How it works` section of both `README.md` and `README.ko.md`, paired with the 2–3 sentence flow summary.

When the repository has a `justfile` (`my-just-preference`) and recurring diagram regeneration is useful, add a thin (<=3 line) `readme-diagrams` recipe backed by a script in `utils/` or `scripts/`, with an overridable `ARCHIFY` variable.

*Done when* `assets/readme/source/how-it-works.json`, `assets/readme/how-it-works-light.svg`, and `assets/readme/how-it-works-dark.svg` exist, `finalize` gates passed with `--repo-root .`, and both READMEs embed the `<picture>` pair.

## 5. Verify and wrap up

Run structural checks before visual review:

- If `~/.codex/skills/beautify-github-readme/scripts/audit_readme.py` exists, run it on both `README.md` and `README.ko.md`.
- Verify bilingual parity: top language switcher links resolve both ways, `##` heading count and order match, all referenced `assets/readme/*.svg` files exist, and CLI/code blocks match across both files.
- Verify every SVG has `viewBox`, `<title>`, and `<desc>`, and omits `<script>`, `<foreignObject>`, external stylesheets, and remote image URLs.
- Verify SVG `font-family` attributes use cross-platform system stacks from `references/svg-and-theme.md` (no macOS-only monospace stack missing `Cascadia Mono` / `Consolas`).

Run visual checks with headless Playwright (pass `executable_path` of a cached `~/.cache/ms-playwright/chromium_headless_shell-*` binary on Linux/macOS, or `%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-*` / `chromium-*` on Windows, if Playwright's default browser is not installed):

- Render `hero-light.svg` and `how-it-works-light.svg` on `#ffffff` and `hero-dark.svg` and `how-it-works-dark.svg` on `#0d1117` at **900px** (desktop README width) and **360px** (mobile width), then inspect the screenshots. When rendering via `page.set_content()`, inline the SVG or use a `data:image/svg+xml;base64,...` URI (Chromium blocks `file://` image loads from `about:blank`).
- Confirm zero clipped or overlapping text, crisp label readability at 900px, acceptable legibility at 360px, and clean contrast on both GitHub light and dark backgrounds.

For a finished `vimkim/*` repository, mention once at handoff (without modifying `vimkim/vimkim`) that it can be added to the profile README via `profile-showcase`.

*Done when* structural checks pass, desktop and mobile light/dark screenshots pass inspection, and both README files are verified.
