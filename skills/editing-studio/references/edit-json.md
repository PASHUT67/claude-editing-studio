# edit.json

Paths are relative to the file. Times are in seconds. `x`, `y`, `w`, `h` and `focus` are fractions from 0 to 1.

```json
{
  "style": "shorts",
  "src": "media/talk.mp4",
  "clips": [
    {"in": 12.4, "out": 14.1, "zoom": [1, 1.1], "focus": [0.5, 0.35]},
    {"in": 14.1, "out": 14.8, "zoom": [2, 2.1], "grade": "bw", "flash": 1,
     "colorPop": {"x": 0.1, "y": 0.35, "w": 0.6, "h": 0.3}}
  ],
  "overlays": [{"type": "subscribe", "at": 6.1, "duration": 1.3, "y": 0.665}],
  "sfx": [{"name": "whoosh", "at": 1.6}],
  "music": {"src": "media/song.mp3", "start": 12}
}
```

## Top level

| Field | Meaning |
|---|---|
| `style` | `shorts`, `edit`, or a style you added |
| `src` | The footage, for clips that name none |
| `crop` | Area of the source to show, for all clips |
| `width`, `height`, `fps` | 1080, 1920 and the style's fps unless given |
| `split` | `facecam` and `gameplay` areas, `badge` image, and optionally `ratio`, `barLeft`, `barRight`, `barHeight`, `badgeSize` |
| `music` | `src`, and optionally `start`, `volume`, `under` (dB below the voice, used when there is no `volume`) and `duck`, the share of the volume left while someone talks |
| `endCard` | Freezes a frame after the last clip: `duration`, `at` (time in the source), `sticker` (image), `y` |
| `captionStyle` | Overrides the style's captions for this video, for example `{"y": 0.6}` |
| `captions` | Extra text: `{"text", "at", "duration", "color", "big"}` |

## clips

They play in this order, back to back. Cut, reorder and repeat freely: captions follow the footage by themselves.

| Field | Meaning |
|---|---|
| `src`, `in`, `out` | Which part of which file |
| `speed` | 2 is twice as fast. Sound speeds up too |
| `ramp` | `[start, end]` speed that changes through the clip. Mutes it |
| `zoom` | `[start, end]`. Below 1 shows black edges |
| `zoomEase` | `linear`, or `snap` to land in 0.18 seconds |
| `focus` | Point the zoom goes to |
| `rotate` | Degrees. The picture grows to hide the corners |
| `grade` | `none`, `vivid`, `bw` or `red`. In a split layout `bw` and `red` change only the gameplay |
| `full` | Split layout only: `true` shows the gameplay without the facecam |
| `smear` | `true` makes the picture fly in with a vertical blur |
| `colorPop` | Area of the final picture that keeps its color in `bw`, measured before the zoom |
| `flash` | White flash into this clip, 0 to 1, or `"warm"` for a light leak |
| `effects` | Any of `shake`, `rgb`, `shrink`, `punchout` |
| `volume` | 1 is unchanged, 0 is silent |
| `captions` | `false` hides them for this clip |
| `crop` | Area of the source for this clip only. In a split layout, the gameplay window for this clip |

## overlays

`type` is `subscribe` (with `text` and `doneText`), `image` (with `src`), `video` (a file with transparency) or `hyperframes` (with `template` and `vars`). All take `at`, `duration`, `x`, `y` and `scale`.

## Sources

Any video FFmpeg can read. Long, HEVC, HDR, 4K and turned phone videos are handled by `render.py`: it takes only the used parts out into `.studio/cuts`.

## sfx

Three ways to name a sound: `name`, `prompt` (made by ElevenLabs while rendering, with optional `seconds`, and kept for next time), or `src` for a file. `"hit": true` puts the strongest moment of the sound on `at`, so a whoosh peaks on the cut.

`name` is one of `whoosh`, `swish`, `impact`, `boom`, `pop`, `click`, `ding`, `glitch`, `riser`. Or give your own `src`. A file of that name in `~/.editing-studio/sfx` replaces the built-in sound. `volume` is 0.55 unless given. An impact goes exactly on it, and a riser should end on the hit (it lasts 1.4 seconds).
