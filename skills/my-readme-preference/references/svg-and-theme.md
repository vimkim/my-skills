# SVG and theme reference

## GitHub `<picture>` embed

Use GitHub's theme-aware `<picture>` element for both the hero banner and the Archify diagram so light and dark GitHub visitors see matching canvases:

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="Project name and plain-language purpose">
  </picture>
</p>
```

Keep `<picture>` embeds identical in `README.md` and `README.ko.md` (with localized `alt` text in `README.ko.md` when helpful).

## Editorial light and dark tokens

Align the hero SVG palette with `slidev-unslop` editorial tokens and GitHub's `#ffffff` / `#0d1117` page surfaces. Keep one accent color per repository.

| Token | Light | Dark | Role |
|---|---|---|---|
| Surface | `#ffffff` | `#0d1117` | Outer canvas fill |
| Tint | `#f8fafc` | `#161b22` | Right-side motif panel or chip background |
| Ink strong | `#0f172a` | `#f0f6fc` | Project title and primary numerals |
| Ink body | `#334155` | `#c9d1d9` | Subtitle and diagram node labels |
| Ink muted | `#64748b` | `#8b949e` | Kicker, metadata captions, secondary labels |
| Hairline | `#e2e8f0` | `#30363d` | Outer frame and inner panel borders (`stroke-width="1"`) |
| Accent | `#0f766e` | `#2dd4bf` | Active indicator, left accent rule, key highlight (or one repo-fitted pair) |
| Danger | `#b91c1c` | `#f85149` | Failure or error state only when semantic |

## Hero SVG canvas and typography

- **Canvas**: `viewBox="0 0 1200 240"` for `Compact` repositories; `viewBox="0 0 1200 320"` for `Full` repositories.
- **Outer frame**: explicit full-canvas `<rect x="1" y="1" width="1198" height="..." rx="12" />` filled with the theme surface and stroked with the 1px hairline border; outer content padding at least `32` SVG units.
- **Inner panels**: `rx="6"` and 1px hairline border on the tint fill.
- **Typography**:
  - Sans stack: `-apple-system, BlinkMacSystemFont, "Segoe UI Variable", "Segoe UI", "Noto Sans", "Liberation Sans", "Malgun Gothic", sans-serif`
  - Monospace stack: `ui-monospace, "Cascadia Mono", "Cascadia Code", Consolas, "SF Mono", SFMono-Regular, Menlo, "Liberation Mono", "DejaVu Sans Mono", "Malgun Gothic", monospace`
  - Why: GitHub renders README SVGs inside sandboxed `<img>` tags without web fonts. macOS-only monospace stacks (`ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace`) miss every named font on Windows and fall through to `Courier New` or Korean bitmap `GulimChe`. Always include Windows system fonts (`Cascadia Mono`, `Consolas`, `Segoe UI Variable`/`Segoe UI`) plus `"Malgun Gothic"` when CJK glyphs appear, and allow enough horizontal padding for `Consolas` width metrics.
- **Minimum font sizes** (evaluated at `900px` desktop render width):
  - Project title: `>= 40` SVG units
  - Subtitle and essential labels: `>= 20` SVG units
  - Supporting labels and motif text: `>= 18` SVG units
- **Composition**: left column holds kicker (short domain/type tag), title, and 1-line plain value statement; right column holds the repository-native motif (CLI snippet, directory tree, pipeline steps, or state flow).
- **Accessibility**: include `<title>` and `<desc>` elements inside every SVG.
- **Forbidden SVG features**: `<script>`, `<foreignObject>`, external stylesheets or web fonts, remote image URLs, CSS animations, gradients, and heavy blur or drop-shadow filters.

## Repository asset layout

```text
assets/readme/
├── hero-light.svg
├── hero-dark.svg
├── demo.gif                    # CLI/TUI or interactive Web demo (when visual)
├── demo-light.png              # Static Web light screenshot (alternative to demo.gif)
├── demo-dark.png               # Static Web dark screenshot (paired with demo-light.png)
├── how-it-works-light.svg      # Default for Full; optional for Compact
├── how-it-works-dark.svg       # Default for Full; optional for Compact
└── source/
    └── how-it-works.json       # Default for Full; optional for Compact
```

Ignore disposable Archify artifacts in `.gitignore`:

```gitignore
assets/readme/source/*.finalize*.json
assets/readme/source/*.delivery.json
.archify/
```
