import React from 'react';
import {Composition} from 'remotion';
import {Edit} from './Edit';
import type {EditProps} from './types';

const empty: EditProps = {
  width: 1080,
  height: 1920,
  fps: 60,
  duration: 1,
  clips: [],
  flashes: [],
  smears: [],
  captions: [],
  captionStyle: {mode: 'plain', font: 'Heebo', weight: 800, size: 54, bigScale: 1.35, y: 0.73},
  overlays: [],
  sfx: [],
};

export const Root: React.FC = () => (
  <Composition
    id="Edit"
    component={Edit}
    defaultProps={empty}
    width={1080}
    height={1920}
    fps={60}
    durationInFrames={60}
    calculateMetadata={({props}) => ({
      width: props.width,
      height: props.height,
      fps: props.fps,
      durationInFrames: Math.max(1, Math.round(props.duration * props.fps)),
    })}
  />
);
