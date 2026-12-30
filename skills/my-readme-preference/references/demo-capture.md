# Demo capture reference

Use this guide when recording or embedding the `Demo` section directly above `Quickstart`.

## Asset selection by repository type

| Repository type | Asset to produce | Notes |
|---|---|---|
| CLI / TUI | `assets/readme/demo.gif` | Record in a dark terminal so one file reads cleanly on both GitHub light and dark themes without doubling repo weight. |
| Web app / Dashboard / Site (interactive) | `assets/readme/demo.gif` | Record in the default light theme (`my-site-preference`) or primary app theme. |
| Web app / Dashboard / Site (mostly static) | `assets/readme/demo-light.png` and `assets/readme/demo-dark.png` | Capture matching `1200x720` light and dark views and embed with `<picture>`. |
| Library, headless daemon, skill collection, or non-visual backend | None (text/code block) | Show a short, real code snippet or terminal output in `Demo` instead of forcing a GIF. |

## Duration, dimensions, and size guardrails

- **Duration**: 5–12 seconds covering one representative end-to-end flow; cap idle pauses and hold the final result frame for 1.5–2 seconds.
- **File size**: target `<= 1–2 MB`. If a GIF exceeds 2 MB, trim pauses, drop fps to 10–12, reduce width, or tighten the terminal/viewport size before committing.
- **Dimensions**:
  - CLI / TUI: `~90x24` to `100x28` terminal cells at a legible font size (`15–16px`).
  - Web: `1200x720` viewport for PNGs; scale video frames to `900–960px` width when converting to GIF.
- **Hygiene**: capture headlessly (no GUI/X11) against sanitized, realistic fixture data without secrets, tokens, or local hostnames unless intentional.

## Reproducible capture commands

### CLI / TUI (`asciinema` + `agg`)

1. Record a headless cast into a temporary directory:
   ```sh
   asciinema rec --cols 96 --rows 24 --idle-time-limit 1.2 -c "<demo-command>" <temp-dir>/demo.cast
   ```
2. Render the optimized dark-terminal GIF:
   ```sh
   agg --theme monokai --font-size 16 --cols 96 --rows 24 --speed 1.2 --last-frame-duration 2 <temp-dir>/demo.cast assets/readme/demo.gif
   ```
3. Verify `assets/readme/demo.gif` size and remove `<temp-dir>`.

### Web (`playwright` + `ffmpeg`)

- **Static light/dark PNGs**: run headless Playwright at `1200x720` (with `prefers-color-scheme: light` and `dark`, or the app's theme toggle) and save `assets/readme/demo-light.png` and `assets/readme/demo-dark.png`.
- **Interactive GIF**: record a headless Playwright video (`record_video_dir="<temp-dir>"` at `1200x720`), then convert with a 2-pass `ffmpeg` palette filter:
  ```sh
  ffmpeg -y -i <temp-dir>/demo.webm -vf "fps=12,scale=960:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3" assets/readme/demo.gif
  ```
- Stop any temporary local server started for capture by its recorded PID, and remove `<temp-dir>`.

## Markdown embed snippets

Single GIF (`CLI / TUI` or interactive `Web`):

```html
<p align="center">
  <img src="./assets/readme/demo.gif" width="100%" alt="Project name demo showing a typical workflow">
</p>
```

Static light/dark Web screenshots:

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/demo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/demo-light.png">
    <img src="./assets/readme/demo-light.png" width="100%" alt="Project name interface preview">
  </picture>
</p>
```

Keep embed tags identical in `README.md` and `README.ko.md` (localizing only `alt` text in `README.ko.md` when helpful).

## Optional `justfile` recipe

When recurring demo regeneration is useful in a `my-just-preference` repository, add a thin (`<= 3` line) `readme-demo` recipe in `justfile` backed by a script in `utils/` or `scripts/`.
