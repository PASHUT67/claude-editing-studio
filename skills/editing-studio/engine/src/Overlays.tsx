import React from 'react';
import {Easing, Img, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {fontFamily} from './Captions';
import type {Overlay} from './types';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** A subscribe button that turns and grows in, is pressed halfway through, and is filled from the press with "subscribed". */
const Subscribe: React.FC<{o: Overlay; t: number}> = ({o, t}) => {
  const press = o.duration * 0.45;
  const enter = interpolate(t, [0, 0.3], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const push = interpolate(t, [press - 0.08, press, press + 0.12], [1, 0.93, 1], clamp);
  const leave = interpolate(t, [o.duration - 0.2, o.duration], [0, 1], {...clamp, easing: Easing.in(Easing.quad)});
  const fill = interpolate(t, [press, press + 0.16], [0, 76], clamp);
  const face = (text: string, color: string, over: boolean): React.ReactNode => (
    <div
      style={{
        gridArea: '1 / 1',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px 26px',
        background: color,
        clipPath: over ? `circle(${fill}% at 50% 50%)` : undefined,
      }}
    >
      {text}
    </div>
  );
  return (
    <div
      dir="auto"
      style={{
        display: 'grid',
        overflow: 'hidden',
        borderRadius: 16,
        transform: `translateY(${leave * 60}px) rotate(${(1 - enter) * 16}deg) scale(${enter * push})`,
        opacity: 1 - leave,
        color: 'white',
        fontFamily: fontFamily('Heebo'),
        fontWeight: 700,
        fontSize: 64,
        lineHeight: 1.1,
        whiteSpace: 'nowrap',
        textShadow: '0 2px 5px rgba(0,0,0,.3)',
      }}
    >
      {face(o.text ?? 'הרשם כמנוי', '#ff0000', false)}
      {face(o.doneText ?? 'נרשמת כמנוי', o.doneColor ?? '#bdbdbd', true)}
    </div>
  );
};

export const OverlayView: React.FC<{o: Overlay}> = ({o}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  let body: React.ReactNode = null;
  if (o.type === 'subscribe') {
    body = <Subscribe o={o} t={t} />;
  } else if (o.type === 'video' && o.src) {
    body = <OffthreadVideo src={staticFile(o.src)} transparent muted style={{width}} />;
  } else if (o.type === 'image' && o.src) {
    const s = o.still ? 1 : interpolate(t, [0, 0.2], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.6))});
    const fade = o.still ? 1 : interpolate(t, [o.duration - 0.15, o.duration], [1, 0], clamp);
    body = <Img src={staticFile(o.src)} style={{width: width * 0.4, transform: `scale(${s})`, opacity: fade}} />;
  }
  return (
    <div
      style={{
        position: 'absolute',
        left: o.x * width,
        top: o.y * height,
        transform: `translate(-50%, -50%) scale(${o.scale})`,
      }}
    >
      {body}
    </div>
  );
};
