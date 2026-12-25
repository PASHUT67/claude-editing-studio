// The shape scripts/render.py hands to Remotion. All times are in seconds.

export type Crop = {x: number; y: number; w: number; h: number}; // fractions 0..1 of the source

export type Clip = {
  src: string;
  start: number; // on the timeline
  duration: number; // on the timeline
  in: number; // in the source
  speed: number;
  ramp?: [number, number]; // speed at the start and end of the clip; mutes the clip
  srcW: number;
  srcH: number;
  crop?: Crop;
  zoom: [number, number];
  zoomEase: 'linear' | 'snap';
  focus: [number, number]; // 0..1, the point the zoom goes towards
  rotate: number;
  grade: 'none' | 'vivid' | 'bw' | 'red'; // in a split layout bw and red leave the facecam alone
  colorPop?: Crop; // area that keeps its color when grade is "bw"
  effects: string[]; // shake | rgb | shrink | punchout
  volume: number;
  freeze?: boolean; // hold the first frame, silent
  full?: boolean; // split layout only: gameplay without the facecam, on its own blurred picture
};

export type Word = {text: string; start: number; end: number; fade?: number}; // start is when it begins to show
export type Caption = {
  start: number;
  end: number;
  lines: Word[][];
  color: string;
  big: boolean;
};

export type CaptionStyle = {
  mode: 'plain' | 'neon';
  font: string;
  weight: number;
  size: number;
  bigScale: number;
  y: number; // 0..1, centre of the caption block
  secondLineColor?: string;
};

export type Overlay = {
  type: 'subscribe' | 'video' | 'image';
  at: number;
  duration: number;
  x: number;
  y: number;
  scale: number;
  src?: string;
  text?: string;
  doneText?: string;
  doneColor?: string;
  still?: boolean; // an image that is simply there: no pop, no fade
};

export type Split = {
  ratio: number; // height share of the facecam
  facecam: Crop;
  gameplay: Crop;
  barLeft: string;
  barRight: string;
  barHeight: number;
  badge?: string;
  badgeSize: number;
};

export type EditProps = {
  width: number;
  height: number;
  fps: number;
  duration: number;
  clips: Clip[];
  flashes: {at: number; strength: number; warm: boolean}[];
  smears: number[]; // moments where the whole picture flies in with a vertical blur
  captions: Caption[];
  captionStyle: CaptionStyle;
  overlays: Overlay[];
  split?: Split;
  music?: {src: string; volume: number; duck: number; start: number};
  sfx: {src: string; at: number; volume: number}[];
};
