// The full video: background, four scenes in a row, then grade, grain and vignette on top.
import React from "react";
import { AbsoluteFill, Series, useVideoConfig } from "remotion";
import "./fonts";
import { theme } from "./theme";
import { BgMesh, Grade, Grain, Vignette } from "./components/layers";
import { Hook } from "./scenes/Hook";
import { Story } from "./scenes/Story";
import { Scan } from "./scenes/Scan";
import { Cta } from "./scenes/Cta";

export const totalSeconds = Object.values(theme.scenes).reduce((a, b) => a + b, 0);

export const OtynxVideo: React.FC = () => {
  const { fps } = useVideoConfig();
  const f = (seconds: number) => Math.round(seconds * fps);
  return (
    <AbsoluteFill style={{ fontFamily: theme.fonts.body, color: theme.colors.text }}>
      <BgMesh />
      <Series>
        <Series.Sequence durationInFrames={f(theme.scenes.hook)}><Hook /></Series.Sequence>
        <Series.Sequence durationInFrames={f(theme.scenes.story)}><Story /></Series.Sequence>
        <Series.Sequence durationInFrames={f(theme.scenes.scan)}><Scan /></Series.Sequence>
        <Series.Sequence durationInFrames={f(theme.scenes.cta)}><Cta /></Series.Sequence>
      </Series>
      <Grade />
      <Grain />
      <Vignette />
    </AbsoluteFill>
  );
};
