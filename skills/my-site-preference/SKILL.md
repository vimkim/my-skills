---
name: my-site-preference
description: Build or rework a personal web site, dashboard, or portal served from a server such as dev2, using just-daemonize, my-just-preference, a light default theme with One Dark dark mode, unslop copy and visuals, an archify page at /architecture, and Scalar OpenAPI docs at /api-docs when exposing HTTP APIs. Use when creating a new site or web dashboard, or reworking an existing one's service, theme, or docs.
---

# My site preference

A **site** here is a small web page or dashboard that a server process runs on dev2 (`192.168.4.2`) for me or the team.
Build every site on the same core pillars in order, plus the conditional API docs pillar when the site exposes HTTP APIs. Each step names the skill it uses and the condition that ends it.

## 1. Service and port

Read `just-daemonize` and follow it. A systemd user service is the default manager on dev2.

- Pick a free port with `ss -Hltn 'sport = :<port>'` before you write it anywhere, and avoid ports other tools use by default (`8000`, `8080`, `3000`).
- The service runs `just serve-dev2`, so the foreground command and the service share one entry point.
- Read data files such as a link list on each request, so an edit needs no restart.
- Make the stop path clean. systemd signals the whole cgroup and `uv run` forwards the same signal, so the server can receive SIGTERM twice: make the handler idempotent and write to stderr with `os.write`, not `print`. `just` exits 143 after SIGTERM; add `SuccessExitStatus=143` to the unit.

*Done when* `just setup` run twice leaves one unit, `just up` serves the page, a `kill -9` of the server process is followed by a systemd restart, and `just restart` logs no failure.

## 2. Recipes

Read `my-just-preference` and follow it: zero-argument recipes for `just --choose`, bodies of at most three lines with longer logic in `utils/`, `serve` on `0.0.0.0` and `serve-dev2` on `192.168.4.2`.

*Done when* `just --chooser 'sh -c "cat >&2"' --choose` lists every everyday recipe and the `serve` bindings resolve to `0.0.0.0` or `192.168.4.2`.

## 3. Light theme by default

The page opens in light theme whatever the system setting is. Dark is an opt-in using the traditional Atom **One Dark** palette.

- Define color tokens on `:root` for light and override them under `:root[data-theme=dark]`. Do not switch on `prefers-color-scheme`.
- Reuse the same One Dark `:root[data-theme=dark]` tokens on every secondary page (`/api-docs`, `/skill`, sub-pages):

  | Role | Hex | Notes |
  | --- | --- | --- |
  | Canvas | `#282c34` | `--bg`, `--paper`, `--page-bg` |
  | Recessed surface | `#21252b` | panels, headers, code blocks, filled-accent ink |
  | Raised / hover | `#2c313a` | hover, active rows (`#323842` / `#3e4451` for stronger states) |
  | Border / hairline | `#3e4451` | `--line`, `--border` (`#4b5263` for strong dividers) |
  | Primary text | `#abb2bf` | `--ink`, `--body` (`#d7dae0` when distinguishing strong headings) |
  | Muted / idle text | `#8e95a3` | WCAG-AA readable secondary text (`#5c6370` for de-emphasized/comment marks) |
  | Single accent | `#61afef` / `#56b6c2` | blue (`#61afef`) or cyan (`#56b6c2`), matching the site's light accent family |
  | Semantic state | `#98c379` / `#e5c07b` / `#e06c75` / `#c678dd` | ok green / warn yellow (orange `#d19a66`) / danger red / merged purple |

- Add a theme button that toggles `data-theme` and saves the choice in `localStorage`, wrapped in `try`/`catch`.
- Apply a saved choice from an inline script in `<head>`, so a dark choice causes no light flash on load.

*Done when* a headless browser with `color_scheme="dark"` opens the page in light theme, and after one button click and a reload it shows the `#282c34` One Dark canvas.

## 4. Unslop

Read `~/.claude/skills/unslop/SKILL.md` and apply its rules to every user-visible string: page copy, descriptions, README, and commit messages. For Korean copy, use plain sentences that say what each item shows.
For visuals, apply the restraint from `slidev-unslop` `references/visual-and-copy-rules.md`: one accent color, hairline borders, a list or table instead of a card grid, no gradients, no decorative emojis.
Semantic colors such as up and down marks are fine when they carry state.

*Done when* every string on the page states a concrete fact, and screenshots show one accent color and no decoration that carries no information.

## 5. Archify page at /architecture

Read `archify` and write an explainer of the finished site's structure and operation, not of a plan. Developers are the readers, so the path is `/architecture`, not `/about`.

- Keep the source in the repository at `docs/architecture.archify.md` and commit the built `docs/architecture.html`. Ignore the receipts: `docs/*.finalize*.json` and `docs/*.delivery.json`.
- Add a `docs` recipe that runs `finalize explainer`, with the archify CLI path overridable by an `ARCHIFY` variable.
- Serve the page at `/architecture`. Link to it from the last line of the root page footer, in the footer's small muted text: only curious readers look for it, so the site list stays first.
- The archify explainer starts in `auto` theme. Serve it in light theme by replacing `let theme = 'auto';` with `let theme = 'light';` when sending the page, and add a test that fails when a rebuilt `docs/architecture.html` no longer contains that line.

*Done when* `/architecture` returns the page in light theme in a headless browser and the last footer line on the root page links to it.

## 6. API docs at /api-docs (when serving HTTP APIs)

Skip this pillar for HTML-only portals and static sites with no API beyond `/health`. When the site exposes JSON or REST endpoints for CLIs, scripts, or external clients, document them with OpenAPI and **Scalar**.

- Serve the OpenAPI 3.x document at `/openapi.json` and the interactive Scalar UI at `/api-docs`.
- Pick the simplest Scalar wiring for the stack: a pinned-version `@scalar/api-reference` CDN `<script>` calling `Scalar.createApiReference` or an official framework integration package.
- Generate `/openapi.json` from code and route schemas whenever the framework supports it. For lightweight servers without schema generation, commit `docs/openapi.yaml` (or `.json`), serve it at `/openapi.json`, and add a test that fails when any public API route is missing from the spec.
- Configure Scalar to open in light theme regardless of system preference (`darkMode: false`, keeping dark mode opt-in).
- Link to `/api-docs` next to the `/architecture` link on the last line of the root page footer, in the same small muted text (for example, `Architecture · API Docs`).

*Done when* `/openapi.json` returns a valid OpenAPI 3.x document covering every public API route, `/api-docs` opens in light theme with no console errors in a headless browser with `color_scheme="dark"`, and the root footer links to it next to `/architecture`.

## Verify and register

- Take headless Playwright screenshots of light, dark, and 390 px mobile widths, then read them. Check for horizontal scroll and console errors. If the Playwright package expects a browser that is not installed, pass `executable_path` of a cached `~/.cache/ms-playwright/chromium_headless_shell-*` build instead of downloading one.
- Register the site with the `cubrid-dev2-site-register` skill. It adds the dev2 portal link, a `sync` recipe in the site's repository, and the `daily-update-cubrid-dev2` entry, or explains why a site that does not run on dev2 stays unregistered.

*Done when* the screenshots pass inspection and the site shows as up on `http://192.168.4.2:9999/`.
