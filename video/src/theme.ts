// theme.ts: the single source of truth for the Otynx video.
// Colors come from website/DESIGN.md. Never inline a color, easing or spring.
import { Easing } from "remotion";

export const theme = {
  colors: {
    bg: "#0B0D0C",
    bgAlt: "#131614",
    term: "#0F1210",
    border: "#252A25",
    primary: "#B8F25C", // THE hero color: at most one element per frame
    accent: "#5AC8FA",  // only as a faint background glow
    text: "#E8ECE6",
    textDim: "#9AA39A",
    fix: "#8FD16A",
    onLevel: "#0B0D0C",
    glow: "rgba(184, 242, 92, 0.45)",
    // Danger levels: only where they mean a level.
    critical: "#FF5A5F",
    high: "#FF8A4C",
    medium: "#F2C94C",
    low: "#5AC8FA",
  },
  fonts: {
    mono: "JetBrains Mono", // display + terminal, loaded in fonts.ts
    body: "Inter",
  },
  // Linear is forbidden.
  ease: {
    out: Easing.bezier(0.16, 1, 0.3, 1),     // entrances
    inOut: Easing.bezier(0.83, 0, 0.17, 1),  // moves
    in: Easing.bezier(0.7, 0, 0.84, 0),      // exits only
  },
  spring: {
    snappy: { damping: 14, stiffness: 160, mass: 0.6 },
    smooth: { damping: 20, stiffness: 90, mass: 1 },
    bouncy: { damping: 11, stiffness: 170, mass: 0.7 },
    counter: { damping: 30, stiffness: 60, mass: 1 },
  },
  // Scene lengths in seconds (frames are always worked out from fps).
  scenes: {
    hook: 3.4,
    story: 3.6,
    scan: 7.6,
    cta: 4.6,
  },
} as const;

export type Level = "critical" | "high" | "medium" | "low";
