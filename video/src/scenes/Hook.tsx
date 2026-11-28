// Scene 1: "Your AI agent reads every file." A file list is scanned and lands on .env.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { theme } from "../theme";
import { Entrance, SceneExit, WordReveal, clamp, useSeconds, useSpringAt } from "../components/motion";

const FILES = ["my-app/", "  src/index.js", "  package.json", "  .env", "  .mcp.json", "  config/test.json", "  README.md"];
const TARGET = 3; // the .env row
const ROW = 66;

export const Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const s = useSeconds();

  // The "agent's eye" slides down the file list, then stops on .env.
  const scanPos = interpolate(frame, [s(1.0), s(2.0)], [1, TARGET], { easing: theme.ease.inOut, ...clamp });
  const barIn = useSpringAt(0.9, theme.spring.snappy);
  const locked = useSpringAt(2.05, theme.spring.bouncy);

  return (
    <SceneExit duration={theme.scenes.hook}>
      <AbsoluteFill style={{ flexDirection: "row", alignItems: "center", padding: "0 150px", gap: 110 }}>
        <div style={{ flex: 1 }}>
          <Entrance delay={0} rise={20}>
            <div style={{ fontFamily: theme.fonts.mono, fontSize: 26, letterSpacing: "0.12em", color: theme.colors.textDim, marginBottom: 28 }}>
              BEFORE YOU START YOUR AGENT
            </div>
          </Entrance>
          <WordReveal
            text="Your AI agent"
            delay={0.12}
            style={{ fontFamily: theme.fonts.mono, fontWeight: 800, fontSize: 96, lineHeight: 1.05, letterSpacing: "-0.03em", color: theme.colors.text }}
          />
          <WordReveal
            text="reads every file."
            delay={0.42}
            style={{ fontFamily: theme.fonts.mono, fontWeight: 800, fontSize: 96, lineHeight: 1.05, letterSpacing: "-0.03em", color: theme.colors.text, marginTop: 8 }}
          />
          <Entrance delay={1.0} rise={24}>
            <div style={{ fontFamily: theme.fonts.body, fontSize: 36, color: theme.colors.textDim, marginTop: 36 }}>
              Including the ones you forgot about.
            </div>
          </Entrance>
        </div>

        <Entrance delay={0.25} rise={60} from={0.96}>
          <div
            style={{
              width: 600, background: theme.colors.term, border: `1px solid ${theme.colors.border}`,
              borderRadius: 20, padding: "26px 0", boxShadow: "0 50px 100px -30px rgba(0,0,0,0.75)",
            }}
          >
            <div style={{ position: "relative" }}>
              {/* scan bar */}
              <div
                style={{
                  position: "absolute", left: 0, right: 0, height: ROW, top: scanPos * ROW,
                  opacity: barIn,
                  background: interpolate(locked, [0, 1], [0, 1]) > 0.5 ? `${theme.colors.critical}22` : `${theme.colors.text}12`,
                  borderLeft: `4px solid ${locked > 0.5 ? theme.colors.critical : theme.colors.textDim}`,
                }}
              />
              {FILES.map((name, i) => {
                const isTarget = i === TARGET;
                return (
                  <Entrance key={name} delay={0.35 + i * 0.12} rise={18} from={0.98}>
                    <div
                      style={{
                        position: "relative", height: ROW, display: "flex", alignItems: "center",
                        justifyContent: "space-between", padding: "0 34px",
                        fontFamily: theme.fonts.mono, fontSize: 30, whiteSpace: "pre",
                        color: isTarget && locked > 0.5 ? theme.colors.critical : i === 0 ? theme.colors.text : theme.colors.textDim,
                        fontWeight: isTarget ? 700 : 400,
                      }}
                    >
                      <span>{name}</span>
                      {isTarget ? (
                        <span
                          style={{
                            fontSize: 20, fontWeight: 700, color: theme.colors.onLevel, background: theme.colors.critical,
                            padding: "4px 10px", borderRadius: 6, opacity: locked,
                            transform: `scale(${interpolate(locked, [0, 1], [0.6, 1])})`,
                          }}
                        >
                          KEY FOUND
                        </span>
                      ) : null}
                    </div>
                  </Entrance>
                );
              })}
            </div>
          </div>
        </Entrance>
      </AbsoluteFill>
    </SceneExit>
  );
};
