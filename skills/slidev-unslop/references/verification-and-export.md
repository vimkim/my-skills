# Verification and Export

## Prerequisites

1. Build dependencies: `@slidev/cli` and `@slidev/theme-default`.
2. Visual verification: `playwright` or `playwright-chromium` (or `PLAYWRIGHT_PKG` pointing to an installed `playwright` package directory).
3. PDF export: `pdf-lib` in addition to Playwright/Chromium.

Install verification/export dependencies in the deck repository when missing:

```bash
npm install -D playwright-chromium pdf-lib
```

## Plain-text export (`scripts/export_text.mjs`)

`scripts/export_text.mjs` strips HTML/Tailwind wrapper markup (`~70%` of raw `slides.md` bytes in dense decks) and emits clean per-slide headings, plain text, and optional speaker notes so copy reviews catch semantic errors without visual noise.

Options:

- `--with-notes`: include `**Speaker Note:**` blockquotes below each slide.
- `--out <path>`: write the plain-text Markdown export to a file instead of stdout.
- `--slides <path>`: read a slide file other than `./slides.md`.

Stderr prints summary metrics (`slides`, `raw_no_notes`, `visible_plain`, and `markup_overhead`). During the plain-text pass, check cross-slide stat consistency (no conflicting numbers across headlines), verify media/GIF captions match what the body prose describes, and confirm transitions between slides read naturally.

## Deterministic content lint (`scripts/lint_deck.mjs`)

`scripts/lint_deck.mjs` parses `slides.md` with `scripts/slide_utils.mjs` and runs six deterministic checks before building (exiting `1` on any error):

1. `slide-ref`: flags hardcoded numeric cross-references (`Slide 4`, `5·6번의 문제`, `슬라이드 3`) in visible text and speaker notes.
2. `stale-term`: scans `slides.md`, configured `extraDocs`, `SPEAKER_SCRIPT.md`, and referenced `.svg` files under `public/` for banned legacy terms from `deck-lint.config.json` or `--ban`.
3. `table-math`: verifies `Total` / `합계` column sums in Markdown pipe tables and whitespace-aligned `<pre>` tables (such as `tokei`), plus `Code + Comments <= Lines` when those headers appear.
4. `asset-exists`: verifies every local `/assets/...` or `/media/...` reference outside `<MediaSlot>` exists and is non-empty under `public/`. Missing `<MediaSlot>` targets emit `[INFO]` unless `--strict-media` is set.
5. `timeline`: when speaker notes exist (or `--require-notes` is set), verifies `[MM:SS - MM:SS]` headers start at `00:00`, advance contiguously without gaps, and end at `--duration` / `config.duration` / headmatter `duration`.
6. `speaker-script`: when `SPEAKER_SCRIPT.md` is present, verifies `### <N>. ... (\`MM:SS - MM:SS\`)` section count, numbering, timestamps, and normalized spoken text match `slides.md` speaker notes.

CLI flags: `--slides <path>`, `--script <path>`, `--config <path>`, `--duration <val>`, `--ban <term>` (repeatable), `--strict-media`, `--require-notes`. When present in the project root, `deck-lint.config.json` is loaded automatically:

```json
{
  "duration": "20min",
  "staleTerms": ["old-name", { "term": "33건", "pattern": "(?:^|[^\\d])33건", "flags": "g" }],
  "extraDocs": ["DEMO_AND_MEDIA_CHECKLIST.md", "public/media/README.md"],
  "strictMedia": false,
  "requireNotes": false
}
```

## Automated visual gate (`scripts/verify_slides.mjs`)

`just verify` runs `scripts/lint_deck.mjs`, `npm run build`, and `scripts/verify_slides.mjs`. `scripts/verify_slides.mjs` serves `dist/` from an in-process HTTP server on `127.0.0.1` (ephemeral port `0`, with SPA fallback), opens each slide at `1280x720` in headless Chromium, and saves `.verify/slide-XX.png`.

Useful options:

- `--slides <N>` or `TOTAL_SLIDES=<N>`: specify slide count explicitly; when omitted, the script probes `1..200` until Slidev redirects away from `/${i}`.
- `--out-dir <path>`: customize screenshot output directory (default: `.verify`).

Failure criteria (causes exit `1`):

- `overflowY > 4` or `overflowX > 4` on the active `.slidev-layout` container.
- Any `<img>` without `data-optional-media="true"` fails to load (`!img.complete || img.naturalWidth === 0`).
- Unexpected `pageerror` events (excluding harmless headless `Wake Lock` errors).
- Unexpected `console.error` messages (excluding optional `/media/` asset 404s handled by `<MediaSlot>`).

## Visual inspection checklist (`read_file`)

DOM metrics alone do not catch visual defects. Inspect every generated `.verify/slide-XX.png` using `read_file` (or an image viewer) and check:

1. **CommonMark `<pre><code>` leaks**: blank lines inside indented `<div>` wrappers cause Markdown to render raw HTML as a grey code block. Remove blank lines inside HTML containers.
2. **Collapsed terminal newlines**: CLI blocks rendered without `<pre class="cli-body">` collapse onto one line. Verify line breaks and alignment in every terminal snippet.
3. **SVG and image cropping**: check `.svg-stage` and `<MediaSlot>` containers for clipped viewBox edges, tiny unreadable text, or dark-theme SVGs placed on light paper.
4. **Footer clearance**: verify `.slide-footer` does not collide with bottom text, tables, or rules.
5. **Contrast and hierarchy**: confirm headings, body text, inline `<code>`, and badges read cleanly on `#ffffff` / `#f8fafc`.
6. **Layout rhythm**: scan consecutive thumbnails to confirm adjacent slides do not repeat the same layout skeleton.

## PDF export (`scripts/export_pdf.mjs`)

Optional, user-triggered only: do not run `just export-pdf` automatically during deck edits or verification unless the user explicitly asks for a PDF export.

`scripts/export_pdf.mjs` renders each slide individually using `page.emulateMedia({ media: 'screen' })` and `page.pdf({ width: '1280px', height: '720px', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } })`, then merges all pages with `pdf-lib`. Emulating `screen` media avoids print-stylesheet overrides that strip colors or reflow 16:9 grids.

Useful options:

- `--out <file>` or `OUT_PDF=<file>`: output PDF path (default: `slides.pdf`).
- `--slides <N>` or `TOTAL_SLIDES=<N>`: override auto-detected slide count.

## Remote and headless server checklist

- Keep `vite.config.ts` with `server: { host: '0.0.0.0', allowedHosts: true }` so Vite 8 serves requests addressed to a LAN hostname (for example `http://dev2:3030/`).
- Ignore `**/dist/**`, `**/.verify/**`, and `**/*.pdf` in `server.watch.ignored` so verification builds and exports do not trigger dev-server reload loops.
- Start dev mode with `--remote --bind 0.0.0.0` and omit `--open` on headless or SSH hosts.
- Serve built static decks with `scripts/serve_dist.mjs`, which supports SPA route fallback (`/1`, `/presenter`, `/overview`) while returning `404` for missing files with extensions.
