# Style: shorts

A light, fast talking-head Short. The footage stays natural and the edit is felt in the rhythm. Numbers live in `styles/shorts.json`.

## What makes it

- **Hook in the first second.** The opening line states the promise ("I'm opening this now, and one of you gets it"). Within half a second there is already a cut to a tight close-up.
- **Black and white inserts.** Only in about the first 8 seconds, on 2 to 4 beats of 0.5 to 0.9 seconds each. Each one has different framing: a close-up of the object, a tilted shot of the face, a very tight face. The rest of the video is in full color, so do not spread them out.
- **Color pop.** In a black and white insert, the important object can stay in color (`colorPop`). Works when the object barely moves during the insert.
- **A flash burns the picture**: overexposed and blurred for a moment, with the caption still readable on it. A full one (`"flash": 1`) on the first insert, a soft one (`0.55`) about 3 seconds in, on a jump to a tighter size. Regular cuts afterwards are hard cuts.
- **Shrinking card.** Once, the black and white picture shrinks on a black background for about half a second, and cuts straight to a tight face.
- **Slow push-in.** Almost every clip zooms in gently, by 6 to 10 percent. Every new sentence resets to a different size, so jump cuts look intended. Go tight (1.3 and more) for a claim or a reaction, and wide when hands show something.
- **Vivid color.** Slightly more contrast and saturation (`"grade": "vivid"`).

## Captions

- 1 to 3 words at a time, one line, white heavy Hebrew sans with a black outline and shadow. Small, about 5 percent of the width per letter, and never a box behind them.
- Always at the same height, about 73 percent down.
- They replace each other instantly, with no animation. Only shouts ("וואווו") are bigger and pop.
- Another speaker gets another color: magenta for the second, light blue for the third.
- Leave out commas and periods. Keep question marks and exclamation marks.

## Graphics and sound

- The subscribe button pops in above the caption on the word "subscribe", gets pressed, is filled from the middle with "subscribed" and leaves. Twice in a minute at most.
- Upbeat instrumental music under the whole video, lowered while someone talks.
- A whoosh on a flash and a click on the button. Nothing else has an added sound: regular cuts, zooms and captions are silent.
- End on the call to action, with no outro.

## From a long recording

Twenty minutes of raw footage become 30 to 60 seconds. The choice of parts is most of the edit, so take your time here.

1. Look at all of it: `sheet.py VIDEO --fps 0.2 --out look.jpg`, and open every sheet.
2. Transcribe, and read all of `VIDEO.transcript.txt`. It also lists the stretches without speech. Good pictures are often there, so look at them.
3. Write down 15 to 25 moments with their times: strong lines, real reactions, surprises, the best-looking shots.
4. Build a story from 6 to 12 of them: promise or strongest moment, what we are looking at, the way there, the peak, the verdict, call to action. A sentence said twice stays once, in its better take. Leave out every beginning that breaks off.
5. `draft.py VIDEO --keep 312.4-318,40-52.5,700-704!` takes the parts in that order. `!` keeps a part whole, for a moment with no words.
6. Look closely at each part you chose (`sheet.py --start 40 --end 52 --fps 4`) before you set its `focus` and `zoom`. The draft places the first inserts blindly: aim each one at a real face or object, or remove it.

## Food

- **Open on the food at its best**, in the first second: the bite, the cheese pull, the cut through the middle, the sauce. Say what is at stake right after ("the most expensive burger in the city").
- **Tight on the food** when it is served, cut, dipped or bitten (1.4 to 1.9, `focus` on the food), wide or on the face for the reaction. The food moves in the picture, so check every zoom on a sheet.
- **Color.** Keep food in color. In a black and white insert use `colorPop` on the food, or leave the insert out.
- **Real sounds.** The crunch, the sizzle and the pour are the sound design. Keep those moments whole with `!`, with no music hit or effect over them. Raise one with `"volume": 1.5`, or lower the music there.
- **The first reaction after a bite** is worth more than any description. Keep the short silence before it, up to about a second.
- **End with the verdict**: a score, a yes or no, or the price, and then the call to action.
- Captions must not cover the food or the mouth. Move them for the whole video with `captionStyle.y`.
- Dish and restaurant names are what the transcription gets wrong most. Check each one, and ask the person if you are not sure.

## Length

30 to 60 seconds. If a sentence does not add to the story or the promise, cut it.
