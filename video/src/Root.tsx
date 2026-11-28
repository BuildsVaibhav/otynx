import React from "react";
import { Composition } from "remotion";
import { OtynxVideo, totalSeconds } from "./Video";

const FPS = 30;

export const Root: React.FC = () => (
  <Composition
    id="OtynxPromo"
    component={OtynxVideo}
    width={1920}
    height={1080}
    fps={FPS}
    durationInFrames={Math.round(totalSeconds * FPS)}
  />
);
