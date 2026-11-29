// Scene 3: `otynx scan` types itself, findings pop in from CRITICAL to LOW, then the score.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { theme, Level } from "../theme";
import { Entrance, SceneExit, useBreathe, useSpringAt } from "../components/motion";
import { Badge, TerminalWindow } from "../components/pieces";

const COMMAND = "otynx scan ./my-app";
const TYPE_START = 0.45; // seconds
const CHARS_PER_SECOND = 24;

const FINDINGS: { level: Level; where: string; title: string; value: string; live?: boolean }[] = [
  { level: "critical", where: ".env:4", title: "Database URL with password", value: "postgres://app:****@prod-db.internal:5432", live: true },
  { level: "high", where: ".mcp.json:10", title: "GitHub token written inside MCP config", value: "ghp_****e5F6" },
  { level: "high", where: ".env:5", title: "OpenAI API key", value: "sk-proj-****fG7h" },
  { level: "medium", where: ".claude/settings.json:4", title: "Bash commands allowed with no deny rules", value: 'allow: "Bash"' },
  { level: "low", where: "config/test.json:2", title: "Stripe TEST key", value: "sk_test_****Bn2m" },
];
const FIRST_FINDING = 1.85;
const PER_FINDING = 0.34;

const SCORE: { n: number; level: Level }[] = [
  { n: 1, level: "critical" },
  { n: 2, level: "high" },
  { n: 1, level: "medium" },
  { n: 1, level: "low" },
];

const mono: React.CSSProperties = { fontFamily: theme.fonts.mono, fontSize: 26, lineHeight: "36px", whiteSpace: "pre" };

export const Scan: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const float = useBreathe(34, 3);

  const typed = Math.max(0, Math.floor(((frame - TYPE_START * fps) / fps) * CHARS_PER_SECOND));
  const shown = COMMAND.slice(0, Math.min(typed, COMMAND.length));
  const doneTyping = typed >= COMMAND.length;
  const cursorOn = Math.sin(frame / 4) > 0;
  const scoreStart = FIRST_FINDING + FINDINGS.length * PER_FINDING + 0.35;

  return (
    <SceneExit duration={theme.scenes.scan}>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
        <Entrance delay={0} rise={70} from={0.95}>
          <div style={{ transform: `translateY(${float}px)` }}>
            <TerminalWindow title="otynx scan ./my-app" width={1580}>
              {/* the command, typed */}
              <div style={{ ...mono, fontSize: 30, lineHeight: "40px" }}>
                <span style={{ color: theme.colors.textDim }}>$ </span>
                <span style={{ color: theme.colors.text, fontWeight: 700 }}>{shown}</span>
                {!doneTyping || frame < (TYPE_START + 1.2) * fps ? (
                  <span style={{ display: "inline-block", width: 15, height: 30, marginLeft: 4, verticalAlign: -4, background: theme.colors.text, opacity: cursorOn ? 0.9 : 0 }} />
                ) : null}
              </div>

              <Entrance delay={1.45} rise={14} from={1}>
                <div style={{ ...mono, color: theme.colors.text, fontWeight: 700, marginTop: 10, marginBottom: 22 }}>
                  Otynx v0.1.3  ·  scanned 5 files in ./my-app
                </div>
              </Entrance>

              {FINDINGS.map((f, i) => {
                const at = FIRST_FINDING + i * PER_FINDING;
                return (
                  <Entrance key={i} delay={at} rise={22} from={0.985} config={theme.spring.snappy}>
                    <div style={{ display: "grid", gridTemplateColumns: "190px 400px 1fr", alignItems: "center", marginBottom: 4 }}>
                      <div><Badge level={f.level} delay={at + 0.05} /></div>
                      <div style={{ ...mono, color: theme.colors.text, fontWeight: 700 }}>{f.where}</div>
                      <div style={{ ...mono, color: theme.colors.text }}>
                        {f.title}
                        {f.live ? <span style={{ color: theme.colors.critical }}> (looks like production)</span> : null}
                      </div>
                    </div>
                    <div style={{ ...mono, fontSize: 22, color: theme.colors.textDim, marginLeft: 190, marginBottom: 16 }}>{f.value}</div>
                  </Entrance>
                );
              })}

              <div style={{ display: "flex", gap: 18, alignItems: "baseline", marginTop: 14, ...mono, fontWeight: 700 }}>
                <Entrance delay={scoreStart} rise={14} from={1}>
                  <span style={{ color: theme.colors.text }}>Score:</span>
                </Entrance>
                {SCORE.map((part, i) => (
                  <React.Fragment key={part.level}>
                    {i > 0 ? <ScoreDot delay={scoreStart + 0.08 + i * 0.1} /> : null}
                    <ScorePart {...part} delay={scoreStart + 0.08 + i * 0.1} />
                  </React.Fragment>
                ))}
              </div>

              <ExitLine delay={scoreStart + 0.75} />
            </TerminalWindow>
          </div>
        </Entrance>
      </AbsoluteFill>
    </SceneExit>
  );
};

// Each count pops in with its real value (counting up from 0 would briefly say "0 critical").
const ScorePart: React.FC<{ n: number; level: Level; delay: number }> = ({ n, level, delay }) => {
  const p = useSpringAt(delay, theme.spring.bouncy);
  return (
    <span
      style={{
        display: "inline-block", color: theme.colors[level], opacity: Math.min(1, p * 1.3),
        transform: `translateY(${interpolate(p, [0, 1], [14, 0])}px) scale(${interpolate(p, [0, 1], [0.8, 1])})`,
      }}
    >
      {n} {level}
    </span>
  );
};

const ScoreDot: React.FC<{ delay: number }> = ({ delay }) => {
  const p = useSpringAt(delay - 0.04, theme.spring.snappy);
  return <span style={{ color: theme.colors.textDim, opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`, display: "inline-block" }}>·</span>;
};

const ExitLine: React.FC<{ delay: number }> = ({ delay }) => (
  <Entrance delay={delay} rise={16} from={1}>
    <div style={{ ...mono, fontSize: 24, color: theme.colors.textDim, marginTop: 14 }}>
      <span style={{ color: theme.colors.critical, fontWeight: 700 }}>exit 1</span>
      {"  ·  something CRITICAL was found: fix it before you start your agent"}
    </div>
  </Entrance>
);
