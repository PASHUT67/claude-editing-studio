# Style: edit

A gaming edit that looks made in After Effects: a facecam above the gameplay, glowing captions, and graphics that move. Numbers live in `styles/edit.json`.

## Layout

- The facecam fills the top 43 percent and the gameplay the rest. A two-color bar with a round badge (the creator's logo or drawn face) sits between them.
- Measure both areas on a real frame of the recording and give them as fractions: `--facecam x,y,w,h --gameplay x,y,w,h`. The face should fill most of its area. In the gameplay, keep the character and the action inside the narrow crop, and leave the game's HUD outside it.
- For one moment where the action is on the side, split the clip there and give it its own `crop`: in a split layout that moves only the gameplay window.
- No facecam in the recording: use the style without `split`, and set `crop` for the gameplay.

- Only gameplay matters for a moment (a prize, a reveal)? Give the clip `"full": true`: the facecam goes away and the gameplay stands in the middle on its own blurred picture.

## First: raw recording or finished edit?

Look before you touch anything. A finished edit already has captions, cuts, flashes, graphics or music in it.

- **Finished edit:** draft with `--finished`. Its music, sounds, cuts and flashes stay exactly as they are. Never add a second music track, never put a flash or a sound on top of one that is there. Do only what the person asked for.
- **Raw recording:** make the whole edit, as below.
- **Raw recording with music in it** (the creator played music while recording): add no music either.

## Movement

Measured on four of the creator's own edits. They are calm. The story carries them, and effects are rare.

- **Hard cuts are the normal cut.** No flash, no whoosh, no zoom. Two of the four edits have no flash at all.
- **A flash means a new subject** or a new scene, one to three in a video: "okay, so...", a jump in time, the moment the answer comes. Read the transcript, pick them, and draft with `--topics 4.5,15.2`. `"flash": "warm"` is a light leak: peach light swells for 0.4 seconds, burns white on the cut and drains off the new scene. `"flash": 1` is a short white one.
- **The first frame is the normal layout**, already talking. `punchout` is an option for a loud opening, not the default.
- **Death or failure in the game:** the gameplay turns `"grade": "red"` (or `bw`) while the facecam keeps its color. Then a second or two of black gameplay while the creator reacts.
- `shake`, `rgb`, `ramp` and `snap` stay available, for one real hit in the video and only when it needs it.

## Captions

- Neon: the text glows in its own color. Every phrase gets the next color: magenta, turquoise, orange, yellow, purple, red. The second line is white.
- Up to 4 words in 2 tight lines, right under the badge, on the dark top of the gameplay.
- In: **Fade Up Words**. Each word fades up when it is said, by opacity only. Never pop, scale, bounce or slide the text.
- Out: a quick soft wipe. The finished phrase wipes away in reading direction in 0.22 seconds, both lines together. Do not slow it down.
- **A word never lies on a word.** The old phrase is gone before the first new word shows. `render.py` times this by itself. Text you add by hand in `captions` replaces the spoken text for that time.
- The glow is its own layer under the letters: light on the edge, a dense cloud of the same color, a wide haze. The letters themselves stay clean and sharp.

## Sound

- **The order is voice, game, music.** The voice is always in front. The game's own sound stays in.
- **Music:** one track from the first frame to the last, steady, about 15 dB under the voice. `render.py` measures both files and sets this by itself. It comes only from the creator: ask once which track they want, and pass it with `--music`. No track means no music, never a made-up one.
- **One effect belongs to the style: `flash`.** It plays on every flash into a new subject, and a flash never comes without it. The draft places both with `--topics`. Its hit lands 0.11 seconds before the picture is whitest, as in the creator's edits. If you add a flash by hand, add its sound too.
- **Nothing else gets a sound by default:** not cuts, captions, like and subscribe, or the end card. See [sounds.md](sounds.md).

## Graphics

- "Like" is said: a big thumb slams in grey, is pressed, and fills with blue (Hyperframes template `like`).
- "Subscribe" is said: the red button is pressed and turns grey with "נרשמת!".
- They come when the words are said, in the middle of the video as well.
- **End card:** right after the last word, the picture smears vertically for a quarter of a second into a frozen frame with the creator's sticker on it, and the music plays alone for about 3 seconds. The draft adds it when there is music. Choose a funny or strong face for the frame with `endCard.at`, and ask the creator for their sticker.

## Length

15 to 30 seconds, built around one funny or surprising thing. Start in the middle of the action.
