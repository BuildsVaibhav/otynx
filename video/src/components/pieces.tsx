// Small branded pieces: level badge, terminal window, the Otynx eye mark.
import React from "react";
import { interpolate } from "remotion";
import { theme, Level } from "../theme";
import { useSpringAt } from "./motion";

export const Badge: React.FC<{ level: Level; delay: number; size?: number }> = ({ level, delay, size = 24 }) => {
  const p = useSpringAt(delay, theme.spring.bouncy);
  const solid = level === "critical";
  return (
    <span
      style={{
        display: "inline-block",
        fontFamily: theme.fonts.mono,
        fontWeight: 800,
        fontSize: size,
        letterSpacing: "0.02em",
        padding: solid ? "2px 10px" : "2px 0",
        borderRadius: 6,
        color: solid ? theme.colors.onLevel : theme.colors[level],
        background: solid ? theme.colors.critical : "transparent",
        opacity: Math.min(1, p * 1.4),
        transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`,
        transformOrigin: "left center",
      }}
    >
      {level.toUpperCase()}
    </span>
  );
};

export const TerminalWindow: React.FC<{ title: string; width: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  title,
  width,
  children,
  style,
}) => (
  <div
    style={{
      width,
      background: theme.colors.term,
      border: `1px solid ${theme.colors.border}`,
      borderRadius: 20,
      boxShadow: "0 50px 100px -30px rgba(0,0,0,0.75)",
      overflow: "hidden",
      ...style,
    }}
  >
    <div
      style={{
        display: "flex", alignItems: "center", gap: 12, padding: "18px 26px",
        borderBottom: `1px solid ${theme.colors.border}`,
        fontFamily: theme.fonts.mono, fontSize: 20, color: theme.colors.textDim,
      }}
    >
      {[0, 1, 2].map((i) => (
        <span key={i} style={{ width: 14, height: 14, borderRadius: "50%", background: "#2C322C" }} />
      ))}
      <span style={{ marginLeft: 12 }}>{title}</span>
    </div>
    <div style={{ padding: "30px 40px 36px" }}>{children}</div>
  </div>
);

/** The Otynx eye: the outline draws itself, then the pupil opens. */
export const EyeMark: React.FC<{ delay: number; size: number; glow?: boolean }> = ({ delay, size, glow = false }) => {
  const draw = useSpringAt(delay, theme.spring.smooth);
  const pupil = useSpringAt(delay + 0.35, theme.spring.bouncy);
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      style={{
        overflow: "visible",
        transform: `scale(${interpolate(draw, [0, 1], [0.8, 1])})`,
        opacity: Math.min(1, draw * 1.5),
        filter: glow ? `drop-shadow(0 0 ${size * 0.18}px ${theme.colors.glow})` : undefined,
      }}
    >
      <path
        d="M4 16c3.5-6 8-9 12-9s8.5 3 12 9c-3.5 6-8 9-12 9s-8.5-3-12-9z"
        fill="none"
        stroke={theme.colors.text}
        strokeWidth={2.2}
        strokeLinejoin="round"
        pathLength={1}
        // While drawing, a dash reveals the outline; once done, a plain closed
        // outline (a finished dash leaves a small notch where its ends meet).
        strokeDasharray={draw < 0.985 ? 1 : undefined}
        strokeDashoffset={draw < 0.985 ? 1 - draw : undefined}
      />
      <ellipse
        cx={16}
        cy={16}
        rx={2.6}
        ry={6.2}
        fill={theme.colors.primary}
        style={{ transformBox: "fill-box", transformOrigin: "center", transform: `scaleY(${pupil})` }}
      />
    </svg>
  );
};
