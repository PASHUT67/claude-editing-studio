import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Freeze,
  OffthreadVideo,
  Sequence,
  interpolate,
  random,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import type {Clip, Crop} from './types';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const FULL: Crop = {x: 0, y: 0, w: 1, h: 1};

const GRADES: Record<Clip['grade'], string> = {
  none: '',
  vivid: 'contrast(1.05) saturate(1.12) brightness(1.02)',
  bw: 'grayscale(1) contrast(1.12)',
  red: 'grayscale(1) contrast(1.3)',
};

/** Shows `crop` of the source so that it covers a box of boxW x boxH pixels. */
const CroppedVideo: React.FC<{
  clip: Clip;
  crop: Crop;
  boxW: number;
  boxH: number;
  muted: boolean;
  filter?: string;
  style?: React.CSSProperties;
}> = ({clip, crop, boxW, boxH, muted, filter, style}) => {
  const {fps} = useVideoConfig();
  const frame = useCurrentFrame();
  const scale = Math.max(boxW / (crop.w * clip.srcW), boxH / (crop.h * clip.srcH));
  const w = clip.srcW * scale;
  const h = clip.srcH * scale;
  const left = boxW / 2 - (crop.x + crop.w / 2) * w;
  const top = boxH / 2 - (crop.y + crop.h / 2) * h;
  const css: React.CSSProperties = {
    position: 'absolute',
    width: w,
    height: h,
    left,
    top,
    maxWidth: 'none',
    filter,
    ...style,
  };
  const src = staticFile(clip.src);

  if (clip.freeze) {
    return (
      <Freeze frame={0}>
        <OffthreadVideo src={src} trimBefore={Math.round(clip.in * fps)} muted style={css} />
      </Freeze>
    );
  }
  if (clip.ramp) {
    // Speed ramp: shift the video's own clock so that this frame shows the remapped source time.
    const [a, b] = clip.ramp;
    const t = frame / fps;
    const sourceT = clip.in + a * t + ((b - a) * t * t) / (2 * clip.duration);
    const sourceFrame = Math.round(sourceT * fps);
    return (
      <Sequence from={frame - sourceFrame} layout="none">
        <OffthreadVideo src={src} muted style={css} />
      </Sequence>
    );
  }
  return (
    <OffthreadVideo
      src={src}
      trimBefore={Math.round(clip.in * fps)}
      playbackRate={clip.speed}
      volume={clip.volume}
      muted={muted || clip.volume === 0}
      style={css}
    />
  );
};

export const ClipView: React.FC<{
  clip: Clip;
  boxW: number;
  boxH: number;
  crop?: Crop;
  muted?: boolean;
  /** The split layout zooms as a whole, so its panes switch the camera off. */
  camera?: boolean;
}> = ({clip, boxW, boxH, crop, muted = false, camera = true}) => {
  const frame = useCurrentFrame();
  const area = crop ?? clip.crop ?? FULL;
  const cam = useCamera(clip);
  const filter = GRADES[clip.grade];
  const rgb = clip.effects.includes('rgb')
    ? interpolate(frame, [0, 14], [14, 0], {...clamp, easing: Easing.out(Easing.quad)})
    : 0;
  const common = {clip, crop: area, boxW, boxH};

  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: 'black'}}>
      <AbsoluteFill style={camera ? cam : undefined}>
        <CroppedVideo {...common} muted={muted} filter={filter} />
        {clip.grade === 'red' ? <AbsoluteFill style={{backgroundColor: '#e0103a', mixBlendMode: 'multiply'}} /> : null}
        {clip.colorPop ? (
          <AbsoluteFill
            style={{
              // Feathered window that lets the color version through on top of the black and white one.
              maskImage: `radial-gradient(closest-side, black 78%, transparent 100%)`,
              WebkitMaskImage: `radial-gradient(closest-side, black 78%, transparent 100%)`,
              maskRepeat: 'no-repeat',
              WebkitMaskRepeat: 'no-repeat',
              maskPosition: `${clip.colorPop.x * boxW}px ${clip.colorPop.y * boxH}px`,
              WebkitMaskPosition: `${clip.colorPop.x * boxW}px ${clip.colorPop.y * boxH}px`,
              maskSize: `${clip.colorPop.w * boxW}px ${clip.colorPop.h * boxH}px`,
              WebkitMaskSize: `${clip.colorPop.w * boxW}px ${clip.colorPop.h * boxH}px`,
            }}
          >
            <CroppedVideo {...common} muted filter={GRADES.vivid} />
          </AbsoluteFill>
        ) : null}
        {rgb > 0.5
          ? (['#ff0000', '#00ffff'] as const).map((c, i) => (
              <AbsoluteFill
                key={c}
                style={{
                  mixBlendMode: 'screen',
                  opacity: 0.5,
                  transform: `translateX(${i === 0 ? rgb : -rgb}px)`,
                }}
              >
                <CroppedVideo {...common} muted filter={filter} />
                <AbsoluteFill style={{backgroundColor: c, mixBlendMode: 'multiply'}} />
              </AbsoluteFill>
            ))
          : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Zoom, rotation, shake and the entry moves of one clip, as CSS. */
export const useCamera = (clip: Clip): React.CSSProperties => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const frames = Math.max(1, Math.round(clip.duration * fps));
  const t = frame / fps;

  let scale =
    clip.zoomEase === 'snap'
      ? interpolate(t, [0, 0.18], clip.zoom, {...clamp, easing: Easing.out(Easing.cubic)})
      : interpolate(frame, [0, frames], clip.zoom, clamp);
  let blur = 0;
  let x = 0;
  let y = 0;
  let rotate = clip.rotate;

  if (clip.effects.includes('punchout')) {
    // Starts tight and flies out to the normal framing, blurred while it moves.
    const ease = Easing.bezier(0.7, 0, 0.2, 1);
    const at = (time: number) => interpolate(time, [0, 0.36], [1.75, 1], {...clamp, easing: ease});
    scale *= at(t);
    blur = Math.min(9, Math.abs(at(t) - at(t - 1 / fps)) * 110 * (fps / 60));
  }
  if (clip.effects.includes('shrink')) {
    // The whole picture becomes a card that shrinks on black.
    scale *= interpolate(t, [0, Math.min(0.55, clip.duration)], [1, 0.68], clamp);
  }
  if (clip.effects.includes('shake')) {
    const power = interpolate(t, [0, 0.45], [1, 0], {...clamp, easing: Easing.out(Easing.quad)});
    const step = Math.floor(t * 30); // new direction 30 times a second at any fps
    x += (random(`x${clip.start}-${step}`) - 0.5) * 70 * power;
    y += (random(`y${clip.start}-${step}`) - 0.5) * 70 * power;
    rotate += (random(`r${clip.start}-${step}`) - 0.5) * 3 * power;
    scale *= 1 + 0.07 * power;
  }
  // A rotated frame has to grow, or its corners show black.
  const rad = (Math.abs(clip.rotate) * Math.PI) / 180;
  if (rad > 0) scale *= Math.cos(rad) + (16 / 9) * Math.sin(rad);

  return {
    transform: `translate(${x}px, ${y}px) rotate(${rotate}deg) scale(${scale})`,
    transformOrigin: `${clip.focus[0] * 100}% ${clip.focus[1] * 100}%`,
    filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
  };
};
