import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Captions} from './Captions';
import {ClipView, useCamera} from './ClipView';
import {OverlayView} from './Overlays';
import type {Clip, EditProps, Split} from './types';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** Facecam on top, gameplay below, a two-color bar with a round badge between them. */
const SplitClip: React.FC<{clip: Clip; split: Split}> = ({clip, split}) => {
  const {width, height} = useVideoConfig();
  const camera = useCamera(clip);
  const topH = Math.round(height * split.ratio);
  const bar = split.barHeight;
  const size = split.badgeSize;
  if (clip.full) {
    const crop = clip.crop ?? split.gameplay;
    const boxH = Math.round(height * 0.733);
    return (
      <AbsoluteFill style={{backgroundColor: 'black', overflow: 'hidden'}}>
        <AbsoluteFill style={{filter: 'blur(28px) brightness(0.8)', transform: 'scale(1.1)'}}>
          <ClipView clip={clip} crop={crop} boxW={width} boxH={height} camera={false} muted />
        </AbsoluteFill>
        <div style={{position: 'absolute', top: (height - boxH) / 2, left: 0, width, height: boxH}}>
          <ClipView clip={clip} crop={crop} boxW={width} boxH={boxH} />
        </div>
      </AbsoluteFill>
    );
  }
  const face: Clip = clip.grade === 'vivid' ? clip : {...clip, grade: 'none'};
  return (
    <AbsoluteFill style={{backgroundColor: 'black', overflow: 'hidden'}}>
      <AbsoluteFill style={camera}>
        <div style={{position: 'absolute', top: 0, left: 0, width, height: topH}}>
          <ClipView clip={face} crop={split.facecam} boxW={width} boxH={topH} camera={false} />
        </div>
        <div style={{position: 'absolute', top: topH, left: 0, width, height: height - topH}}>
          <ClipView clip={clip} crop={clip.crop ?? split.gameplay} boxW={width} boxH={height - topH} camera={false} muted />
        </div>
        <div
          style={{
            position: 'absolute',
            top: topH - bar / 2,
            width,
            height: bar,
            background: `linear-gradient(to right, ${split.barLeft} 50%, ${split.barRight} 50%)`,
          }}
        />
        {split.badge ? (
          <div
            style={{
              position: 'absolute',
              left: (width - size) / 2,
              top: topH - size / 2,
              width: size,
              height: size,
              borderRadius: '50%',
              overflow: 'hidden',
              background: `linear-gradient(to right, ${split.barLeft} 50%, ${split.barRight} 50%)`,
              boxShadow: '-26px -16px 0 -4px #2b2f3c',
            }}
          >
            <Img src={staticFile(split.badge)} style={{width: '100%', height: '100%', objectFit: 'contain'}} />
          </div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Flashes: React.FC<{flashes: EditProps['flashes']}> = ({flashes}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  return (
    <>
      {flashes.map((f, i) => {
        const d = t - f.at;
        if (d < -0.4 || d > 0.5) return null;
        if (!f.warm) return null; // drawn by Burn
        // A light leak: peach light swells over the old scene, burns to white on the cut, and drains off the new one.
        const leak = f.strength * interpolate(d, [-0.4, -0.03, 0.02, 0.45], [0, 0.95, 0.6, 0], clamp);
        const white = f.strength * interpolate(d, [-0.1, -0.02, 0, 0.07], [0, 1, 1, 0], clamp);
        return (
          <AbsoluteFill key={i}>
            <AbsoluteFill style={{opacity: leak, background: 'linear-gradient(200deg, #ff8f7a, #ffd9a0 55%, #fff1d6)'}} />
            <AbsoluteFill style={{backgroundColor: 'white', opacity: white}} />
          </AbsoluteFill>
        );
      })}
    </>
  );
};

/** A white flash: the picture is overexposed and blurred for a moment, like a camera flash. Below 0.7 it never turns fully white. */
const Burn: React.FC<{flashes: EditProps['flashes']; children: React.ReactNode}> = ({flashes, children}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const f = flashes.find((x) => !x.warm && t > x.at - 0.12 && t < x.at + 0.32);
  const k = f ? f.strength * interpolate(t - f.at, [-0.12, -0.02, 0.03, 0.12, 0.32], [0, 1, 1, 0.45, 0], clamp) : 0;
  return (
    <AbsoluteFill
      style={
        k > 0.01
          ? {filter: `brightness(${1 + k * 2.6}) blur(${k * 9}px)`, transform: `scale(${1 + k * 0.13}) rotate(${k * 2.5}deg)`}
          : undefined
      }
    >
      {children}
      {k > 0.6 ? <AbsoluteFill style={{backgroundColor: 'white', opacity: (k - 0.6) / 0.4}} /> : null}
    </AbsoluteFill>
  );
};

/** For a quarter of a second after each moment, the whole picture drops into place, blurred along its path. */
const Smear: React.FC<{at: number[]; children: React.ReactNode}> = ({at, children}) => {
  const {fps, height} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const from = at.find((a) => t >= a - 0.001 && t < a + 0.25);
  const left = from === undefined ? 0 : (1 - (t - from) / 0.25) ** 2;
  return (
    <AbsoluteFill
      style={
        left > 0
          ? {filter: `url(#smear) brightness(${1 + left * 0.5})`, transform: `translateY(${-left * 0.06 * height}px) scale(${1 + left * 0.14})`}
          : undefined
      }
    >
      {left > 0 ? (
        <svg width="0" height="0" style={{position: 'absolute'}}>
          <filter id="smear" x="0" y="0" width="1" height="1">
            <feGaussianBlur stdDeviation={`0 ${left * 150}`} edgeMode="duplicate" />
          </filter>
        </svg>
      ) : null}
      {children}
    </AbsoluteFill>
  );
};

const Music: React.FC<Pick<EditProps, 'music' | 'captions' | 'duration'>> = ({music, captions, duration}) => {
  const {fps} = useVideoConfig();
  if (!music) return null;
  return (
    <Audio
      src={staticFile(music.src)}
      trimBefore={Math.round(music.start * fps)}
      loop
      loopVolumeCurveBehavior="extend"
      volume={(f) => {
        const t = f / fps;
        // Lower the music while someone talks, with a soft edge around every phrase.
        let talk = 0;
        for (const c of captions) {
          talk = Math.max(talk, interpolate(t, [c.start - 0.15, c.start, c.end, c.end + 0.3], [0, 1, 1, 0], clamp));
        }
        const fade = interpolate(t, [duration - 0.4, duration], [1, 0], clamp);
        return music.volume * (1 - talk * (1 - music.duck)) * fade;
      }}
    />
  );
};

export const Edit: React.FC<EditProps> = (p) => {
  const f = (s: number) => Math.round(s * p.fps);
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Smear at={p.smears}>
      <Burn flashes={p.flashes}>
      {p.clips.map((c, i) => (
        <Sequence key={i} from={f(c.start)} durationInFrames={Math.max(1, f(c.start + c.duration) - f(c.start))}>
          {p.split ? <SplitClip clip={c} split={p.split} /> : <ClipView clip={c} boxW={p.width} boxH={p.height} />}
        </Sequence>
      ))}
      </Burn>
      <Flashes flashes={p.flashes} />
      <Captions captions={p.captions} style={p.captionStyle} />
      {p.overlays.map((o, i) => (
        <Sequence key={i} from={f(o.at)} durationInFrames={Math.max(1, f(o.duration))}>
          <OverlayView o={o} />
        </Sequence>
      ))}
      </Smear>
      <Music music={p.music} captions={p.captions} duration={p.duration} />
      {p.sfx.map((s, i) => (
        <Sequence key={i} from={Math.max(0, f(s.at))}>
          <Audio src={staticFile(s.src)} volume={s.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
