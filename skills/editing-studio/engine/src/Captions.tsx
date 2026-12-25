import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont as assistant} from '@remotion/google-fonts/Assistant';
import {loadFont as heebo} from '@remotion/google-fonts/Heebo';
import {loadFont as rubik} from '@remotion/google-fonts/Rubik';
import type {Caption, CaptionStyle} from './types';

const opts = {subsets: ['hebrew', 'latin'] as ('hebrew' | 'latin')[]};
const FONTS: Record<string, string> = {
  Assistant: assistant('normal', {weights: ['800'], ...opts}).fontFamily,
  Heebo: heebo('normal', {weights: ['700', '800', '900'], ...opts}).fontFamily,
  Rubik: rubik('normal', {weights: ['800', '900'], ...opts}).fontFamily,
};
export const fontFamily = (name: string) => FONTS[name] ?? name;

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
// Words come in like the After Effects preset "Fade Up Words": opacity only, nothing moves or scales.
// scripts/render.py times the words so that a caption is gone before the next one starts: words never lie on words.
const WORD_IN = 0.24; // seconds each word takes to fade up
const EXIT = 0.22; // seconds a finished caption takes to wipe away. render.py knows this number too

const isRtl = (c: Caption) => /[\u0590-\u06ff]/.test(c.lines.flat().map((w) => w.text).join(' '));

const outline =
  '0 0 3px #000, 2px 2px 3px #000, -2px 2px 3px #000, 2px -2px 3px #000, -2px -2px 3px #000, 0 5px 12px rgba(0,0,0,.85)';
// Light on the edge of the letters, shade over a dense cloud of the same color, and a wide haze.
// The shade makes the cloud deep instead of pale on a bright sky, and cannot be seen on a dark picture.
const glow = (c: string) =>
  `0 0 3px ${c}, 0 0 9px ${c}, 0 0 26px rgba(0,0,0,.5), 0 0 34px ${c}, 0 0 50px rgba(0,0,0,.4), 0 0 48px ${c}, 0 0 95px ${c}, 0 0 150px ${c}`;

type Layer = 'glow' | 'text';

const Line: React.FC<{
  caption: Caption;
  index: number;
  style: CaptionStyle;
  t: number;
  layer: Layer;
}> = ({caption, index, style, t, layer}) => {
  const neon = style.mode === 'neon';
  const color = index > 0 && style.secondLineColor ? style.secondLineColor : caption.color;
  const shadow = !neon ? outline : layer === 'glow' ? glow(color) : undefined;
  return (
    <div style={{whiteSpace: 'nowrap', color, textShadow: shadow}}>
      {caption.lines[index].map((w, i) => {
        // Neon words appear as they are spoken; plain captions show the whole phrase at once.
        const p = neon ? interpolate(t, [w.start, w.start + Math.min(WORD_IN, w.fade ?? WORD_IN)], [0, 1], clamp) : 1;
        return (
          <React.Fragment key={i}>
            {i > 0 ? ' ' : null}
            <span style={{opacity: p}}>{w.text}</span>
          </React.Fragment>
        );
      })}
    </div>
  );
};

const Block: React.FC<{c: Caption; style: CaptionStyle; t: number; layer: Layer}> = ({c, style, t, layer}) => {
  const {height} = useVideoConfig();
  const neon = style.mode === 'neon';
  const out = neon ? interpolate(t, [c.end, c.end + EXIT], [0, 1], clamp) : 0;
  const pop =
    c.big && !neon
      ? interpolate(t, [c.start, c.start + 0.12], [0.8, 1], {...clamp, easing: Easing.out(Easing.back(2))})
      : 1;
  const rtl = isRtl(c);
  // The wipe runs in reading direction, over both lines together.
  // The mask sits on a padded box, so the glow is not cut. The wipe crosses only the text, not the padding.
  const pad = neon ? 170 : 20;
  const edge = `(${pad}px + (100% - ${2 * pad}px) * ${out * 1.15})`;
  const soft = '(100% - ' + 2 * pad + 'px) * 0.15';
  const mask =
    out > 0
      ? `linear-gradient(to ${rtl ? 'left' : 'right'}, transparent calc(${edge} - ${soft}), black calc(${edge}))`
      : undefined;
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        top: style.y * height,
        transform: `translateY(-50%) scale(${pop})`,
        display: 'flex',
        justifyContent: 'center',
      }}
    >
      <div
        dir={rtl ? 'rtl' : 'ltr'}
        style={{
          padding: pad,
          textAlign: 'center',
          opacity: layer === 'glow' ? 1 - out : 1, // the light goes out while the letters leave
          maskImage: mask,
          WebkitMaskImage: mask,
          fontFamily: fontFamily(style.font),
          fontWeight: style.weight,
          fontSize: style.size * (c.big ? style.bigScale : 1),
          lineHeight: neon ? 0.86 : 1.1,
        }}
      >
        {c.lines.map((_, i) => (
          <Line key={i} caption={c} index={i} style={style} t={t} layer={layer} />
        ))}
      </div>
    </div>
  );
};

export const Captions: React.FC<{captions: Caption[]; style: CaptionStyle}> = ({captions, style}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const neon = style.mode === 'neon';
  const now = captions.filter((c) => t >= c.start && t < c.end + (neon ? EXIT : 0));
  const layers: Layer[] = neon ? ['glow', 'text'] : ['text'];
  return (
    <AbsoluteFill>
      {/* All light first and all letters on top, so no glow washes over a word. */}
      {layers.map((layer) => now.map((c) => <Block key={`${layer}-${c.start}`} c={c} style={style} t={t} layer={layer} />))}
    </AbsoluteFill>
  );
};
