// Scene 4: the eye opens, "See what your AI agent can reach.", install command, scan.otynx.com.
import React from "react";
import { AbsoluteFill } from "remotion";
import { theme } from "../theme";
import { Entrance, SceneExit, WordReveal, useBreathe } from "../components/motion";
import { EyeMark } from "../components/pieces";

const headline: React.CSSProperties = {
  fontFamily: theme.fonts.mono, fontWeight: 800, fontSize: 104, lineHeight: 1.05,
  letterSpacing: "-0.035em", justifyContent: "center",
};

export const Cta: React.FC = () => {
  const float = useBreathe(28, 4);
  return (
    <SceneExit duration={theme.scenes.cta} exit={0.5}>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
        <div style={{ transform: `translateY(${float}px)`, marginBottom: 44 }}>
          {/* the one hero-colored element in this scene: the eye's pupil */}
          <EyeMark delay={0.05} size={150} glow />
        </div>

        <WordReveal text="See what your AI agent" delay={0.45} perWord={0.08} gap={30} style={{ ...headline, color: theme.colors.textDim }} />
        <WordReveal text="can reach." delay={0.95} perWord={0.1} gap={30} style={{ ...headline, color: theme.colors.text, marginTop: 6 }} />

        <Entrance delay={1.55} rise={22}>
          <div style={{ fontFamily: theme.fonts.body, fontSize: 34, color: theme.colors.textDim, marginTop: 40 }}>
            Free · offline · open source
          </div>
        </Entrance>

        <div style={{ display: "flex", gap: 28, alignItems: "center", marginTop: 44 }}>
          <Entrance delay={1.8} rise={26} from={0.92}>
            <div
              style={{
                fontFamily: theme.fonts.mono, fontSize: 36, fontWeight: 700, color: theme.colors.text,
                background: theme.colors.term, border: `1px solid ${theme.colors.border}`, borderRadius: 14,
                padding: "18px 30px",
              }}
            >
              <span style={{ color: theme.colors.textDim }}>$ </span>pip install otynx
            </div>
          </Entrance>
          <Entrance delay={1.95} rise={26} from={0.92}>
            <div style={{ fontFamily: theme.fonts.mono, fontSize: 40, fontWeight: 800, color: theme.colors.text, letterSpacing: "-0.02em" }}>
              scan.otynx.com
            </div>
          </Entrance>
        </div>
      </AbsoluteFill>
    </SceneExit>
  );
};
