# Sound effects

Few sounds, in the right places. This is what the creator's four edits do, measured by searching their audio for the creator's own flash sound:

| On the screen | Sound |
|---|---|
| Flash into a new subject | `flash`, every time. Two in the first edit, four in the Fortnite one, and all six lie on a flash |
| Edit that opens with a flash | `flash` on it too |
| Edit without flashes | no added flash sound. Two of the four are like this |
| Smear into the end card | nothing added, the music plays on |
| Like and subscribe, captions, normal cuts | nothing added |
| Crash, fall, prize, death | the game's own sound, so keep it audible |

So a normal edit has one to four effects, all of them `flash`. Add another only when the person asks for it.

The sound is `engine/sfx/flash.wav`. It is loud, almost at the level of the voice.

## Other sounds, on request

ElevenLabs can make one from a description. The person needs a key from https://elevenlabs.io/app/settings/api-keys with access to sound effects, and pastes it into `~/.editing-studio/.env` as `ELEVENLABS_API_KEY=...`. Whether the result may be used in monetized videos depends on their plan. `python scripts/sounds.py "a metal door slams" --seconds 1.2` makes one, `--pack` makes the set in `styles/sounds.json`. The cost is about 40 credits a second.

A file in `~/.editing-studio/sfx` named like a built-in sound, for example `flash.wav`, replaces it in every edit.

## Writing a prompt

In edit.json: `{"prompt": "...", "seconds": 1.2, "at": 12.6, "hit": true, "volume": 0.5}`

- English, one sound, concrete: what it is, how it feels, how it ends. "Heavy wooden chest creaks open, then a short golden shimmer".
- End with "one-shot, no music", or you get a melody.
- Short: 0.5 to 2 seconds.
- Words that help: impact, whoosh, braam, glitch, sub bass, tight, dry, short tail.
