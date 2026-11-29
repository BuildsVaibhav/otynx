# Otynx demo video

The 19-second motion-graphics video on scan.otynx.com, made with
[Remotion](https://www.remotion.dev/) (React components rendered frame by frame).

This folder is only for making the video. Otynx itself doesn't use any of it.

## Scenes

| Seconds | Scene | File |
|---|---|---|
| 0.0–3.4 | "Your AI agent reads every file": a file list is scanned and stops on `.env` | `src/scenes/Hook.tsx` |
| 3.4–7.0 | The key, and a counter to 9 seconds: "to delete a live database" | `src/scenes/Story.tsx` |
| 7.0–14.6 | `otynx scan` types itself; findings pop in from CRITICAL to LOW; exit 1 | `src/scenes/Scan.tsx` |
| 14.6–19.2 | The eye logo opens: "See what your AI agent can reach.", install, scan.otynx.com | `src/scenes/Cta.tsx` |

All colors, motion curves, springs and scene lengths are in `src/theme.ts`
(colors match `website/DESIGN.md`).

## Rebuild it

You need Node.js and ffmpeg.

```bash
cd video
npm install
npm run studio          # preview and scrub through it in the browser
npm run render          # writes out/otynx-master.mp4 (1920x1080)
```

Then make the small web version and the poster image for the website:

```bash
ffmpeg -y -i out/otynx-master.mp4 -vf "scale=1600:-2:flags=lanczos" -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -movflags +faststart -an ../website/assets/video/otynx-demo.mp4
ffmpeg -y -ss 13.9 -i out/otynx-master.mp4 -frames:v 1 -vf "scale=1600:-2:flags=lanczos" -q:v 4 ../website/assets/video/otynx-demo-poster.jpg
```

Check a few frames before publishing, e.g.
`npx remotion still src/index.ts OtynxPromo out/check.png --frame 330`.

The video has no sound: on the website it plays muted on a loop.
