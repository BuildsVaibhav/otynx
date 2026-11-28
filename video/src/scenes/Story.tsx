// Scene 2: the key, then a counter to 9 seconds: "to delete a live database."
import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { theme } from "../theme";
import { Entrance, SceneExit, WordReveal, useBreathe, useSpringAt } from "../components/motion";

export const Story: React.FC = () => {
  const count = useSpringAt(0.75, theme.spring.counter);
  const countIn = useSpringAt(0.7, theme.spring.snappy);
  const seconds = interpolate(count, [0, 1], [0, 9]);
  const float = useBreathe(26, 4);

  return (
    <SceneExit duration={theme.scenes.story}>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
        <Entrance delay={0.05} rise={40} from={0.92}>
          <div
            style={{
              fontFamily: theme.fonts.mono, fontSize: 40, padding: "22px 34px",
              background: theme.colors.term, border: `1px solid ${theme.colors.border}`, borderRadius: 16,
              color: theme.colors.text, boxShadow: "0 40px 80px -30px rgba(0,0,0,0.7)",
            }}
          >
            DATABASE_URL=postgres://app:<span style={{ color: theme.colors.textDim }}>****</span>@prod-db.internal
          </div>
        </Entrance>

        <div
          style={{
            marginTop: 40, display: "flex", alignItems: "baseline", gap: 24,
            opacity: countIn,
            transform: `translateY(${interpolate(countIn, [0, 1], [40, 0]) + float}px) scale(${interpolate(countIn, [0, 1], [0.9, 1])})`,
          }}
        >
          <span
            style={{
              fontFamily: theme.fonts.mono, fontWeight: 800, fontSize: 280, lineHeight: 1,
              letterSpacing: "-0.05em", color: theme.colors.critical, fontVariantNumeric: "tabular-nums",
            }}
          >
            {seconds.toFixed(1)}s
          </span>
        </div>

        <WordReveal
          text="One agent used a key like this to delete a live database."
          delay={1.35}
          perWord={0.07}
          gap={14}
          style={{
            justifyContent: "center", maxWidth: 1300, marginTop: 34,
            fontFamily: theme.fonts.body, fontSize: 44, fontWeight: 500, color: theme.colors.textDim, textAlign: "center",
          }}
        />
      </AbsoluteFill>
    </SceneExit>
  );
};
