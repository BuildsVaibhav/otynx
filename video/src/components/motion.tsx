// Reusable motion pieces. Every timing is in SECONDS and turned into frames with fps.
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "../theme";

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

type SpringConfig = { damping: number; stiffness: number; mass: number };

/** Seconds -> frames. */
export const useSeconds = () => {
  const { fps } = useVideoConfig();
  return (seconds: number) => Math.round(seconds * fps);
};

/** A 0..1 spring that starts at `delay` seconds. */
export const useSpringAt = (delay: number, config: SpringConfig = theme.spring.smooth) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - Math.round(delay * fps), fps, config });
};

/** Fade + rise + scale together (never a lone fade). */
export const Entrance: React.FC<{
  delay?: number;
  rise?: number;
  from?: number;
  config?: SpringConfig;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ delay = 0, rise = 40, from = 0.94, config = theme.spring.smooth, style, children }) => {
  const p = useSpringAt(delay, config);
  return (
    <div
      style={{
        opacity: p,
        transform: `translateY(${interpolate(p, [0, 1], [rise, 0])}px) scale(${interpolate(p, [0, 1], [from, 1])})`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Word-by-word reveal. `highlight` words get the hero color (use on ONE phrase). */
export const WordReveal: React.FC<{
  text: string;
  delay?: number;
  perWord?: number; // seconds between words
  gap?: number;     // px, never em
  highlight?: string[];
  highlightStyle?: React.CSSProperties;
  style?: React.CSSProperties;
}> = ({ text, delay = 0, perWord = 0.1, gap = 22, highlight = [], highlightStyle, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ display: "flex", flexWrap: "wrap", columnGap: gap, ...style }}>
      {text.split(" ").map((word, i) => {
        const p = spring({
          frame: frame - Math.round((delay + i * perWord) * fps),
          fps,
          config: theme.spring.snappy,
        });
        const isHighlight = highlight.includes(word);
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              opacity: p,
              transform: `translateY(${interpolate(p, [0, 1], [34, 0])}px) scale(${interpolate(p, [0, 1], [0.96, 1])})`,
              ...(isHighlight ? highlightStyle : {}),
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

/** Wraps a scene: fast exit (rise + fade + slight shrink) at the end. */
export const SceneExit: React.FC<{ duration: number; exit?: number; children: React.ReactNode }> = ({
  duration,
  exit = 0.4,
  children,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const end = Math.round(duration * fps);
  const t = interpolate(frame, [end - Math.round(exit * fps), end], [0, 1], { easing: theme.ease.in, ...clamp });
  return (
    <AbsoluteFill style={{ opacity: 1 - t, transform: `translateY(${-44 * t}px) scale(${1 - 0.03 * t})` }}>
      {children}
    </AbsoluteFill>
  );
};

/** Gentle idle motion for anything on screen more than ~2 seconds. */
export const useBreathe = (period = 30, amount = 3) => {
  const frame = useCurrentFrame();
  return Math.sin(frame / period) * amount;
};
