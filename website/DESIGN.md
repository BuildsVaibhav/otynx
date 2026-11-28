# Otynx website: design system

The feeling: **technical, calm, trustworthy**. It's a security tool for
developers, so the site should look like a well-made terminal tool. Not
flashy, and never "AI-generated". The terminal output IS the hero image.

Not based on studied reference sites (the UXKIN library wasn't connected).
These decisions follow the brand's own logic: the name sounds like *lynx*,
a cat with sharp eyes, and the product's output is a coloured terminal report.

## Color

Dark mode is the default look; light mode is fully supported (system
setting, plus a toggle that's remembered). The terminal blocks stay dark
in both modes, because that's what a real terminal looks like.

| Token | Dark | Light | Role |
|---|---|---|---|
| `--bg` | `#0B0D0C` | `#FAFAF7` | Page background |
| `--surface` | `#131614` | `#FFFFFF` | Cards, sidebar, table headers |
| `--term` | `#0F1210` | `#0F1210` | Terminal and code blocks (always dark) |
| `--border` | `#252A25` | `#E1E4DD` | Lines, card edges |
| `--text` | `#E8ECE6` | `#141714` | Body text and headings |
| `--muted` | `#9AA39A` | `#545B54` | Secondary text, captions (≥ 7:1) |
| `--primary` | `#B8F25C` | `#3A7D0A` | THE action color: buttons, links, focus ring |
| `--on-primary` | `#0B0D0C` | `#FFFFFF` | Text on primary buttons |
| `--critical` | `#FF5A5F` | same | CRITICAL level, errors |
| `--high` | `#FF8A4C` | same | HIGH level |
| `--medium` | `#F2C94C` | same | MEDIUM level, warnings |
| `--low` | `#5AC8FA` | same | LOW level, info |

Rules: one primary color only (lime / deep green). The four level colors
appear only where they mean a danger level (terminal output, level badges,
the scoring table), never as decoration. Level badges use dark text
(`#0B0D0C`) on the level color. No gradients on text, no glassmorphism.

## Typography

No web fonts: the site loads **nothing from third parties**, which matches
the tool's offline promise and makes it fast.

- **Mono** (headings, code, terminal, labels): `ui-monospace, "Cascadia Code", "JetBrains Mono", "SF Mono", Menlo, Consolas, monospace`
- **Sans** (body text): `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`

Scale (size / line height): 13/20 label · 14/22 small & code · 16/26 body ·
18/30 lead · 22/30 h3 · 30/38 h2 · clamp(36px→60px)/1.08 hero h1.
Weights: 400 body, 600 headings & buttons, 700 hero only.
Prose lines max 72 characters (`--prose: 72ch`).

## Spacing

4-based scale: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96 (`--s1` to `--s9`).
Page width 1120px with 24px side padding (16px on phones).
Sections are 96px apart on desktop, 64px on phones.

## Shape and depth

Radius: 4px (badges, inputs), 8px (buttons, code), 12px (cards, terminal windows).
One shadow, only on terminal windows: `0 24px 60px -24px rgba(0,0,0,.55)`.
Everything else is flat with 1px borders.

## Components

- **Buttons**: *primary* (primary background, on-primary text), *secondary*
  (1px border, text color), *quiet* (text link with arrow). Hover: slightly
  brighter or darker. Focus: 2px primary outline, 2px offset. Disabled: 50% opacity.
- **Links**: primary color, underlined in prose; underline thickens on hover.
- **Code block**: `--term` background, mono 14px, a copy button at top right
  that says "Copied" for 1.5s.
- **Terminal window**: code block plus a title bar with three dots and a title.
- **Tabs** (install methods): underlined active tab, arrow-key navigation.
- **Callout**: left border in a level color, for notes and warnings.
- **Tables**: full-width, surface-coloured header, scroll sideways on phones.
- **Nav**: sticky top bar with logo, links, GitHub button and theme toggle;
  a menu button on phones.
- **Docs layout**: sticky sidebar (table of contents) on desktop, collapsible on phones.
- **Footer**: links, license, the "your own machine only" line.

## Motion

- **Demo video** (`assets/video/otynx-demo.mp4`, source in `/video`, made with
  Remotion): plays muted on a loop **only while on screen**, with a Pause/Play
  button. It never autoplays when the visitor's device asks for reduced motion.
- **Scroll reveal** on the home page: blocks rise 28px and fade in with an
  ease-out curve (`cubic-bezier(.16,1,.3,1)`, 0.8s), siblings 70ms apart.
  It's added by JavaScript only when motion is OK and the page is visible,
  so content is never hidden without it.
- No linear motion, no constant movement: things move in, then hold still.

## Imagery and icons

- The main image is the **real terminal output**, rebuilt in HTML so it's
  sharp, accessible and themable (plus `docs/demo.svg` in the repo README).
- Icons: small inline SVG line icons, 1.75px stroke, `currentColor`.
  **No emoji as icons.**
- Logo: the wordmark `otynx` in mono with a small "eye" mark (two arcs and a
  pupil), drawn in SVG.
