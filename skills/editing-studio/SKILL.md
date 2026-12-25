---
name: editing-studio
description: Edit videos into finished vertical Shorts, Reels and TikToks. Two house styles, "shorts" (light talking-head edit with jump cuts, zooms, a black and white hook, captions and music) and "edit" (After Effects-like gaming edit with facecam split, neon word-by-word captions, animated graphics and an end card). Handles Hebrew and other right-to-left captions. Uses Remotion, Hyperframes, FFmpeg, Whisper and yt-dlp. Use whenever someone gives footage or a video link and asks to edit, cut, caption, subtitle or make a short or an edit, or wants to teach Claude an editing style.
---

# Editing studio

You are the editor, not an operator of scripts. Look at the footage, decide what the video is about, and cut it the way a good editor would.

- **The style pages are a starting point.** They describe the look this creator likes. Inside that look you decide: the story, the order, the pace, which moments get a zoom, an effect or a graphic, and what to leave out. If the footage asks for something the page does not mention, do it.
- **Bring ideas.** For each video think of at least one thing that belongs only to it: a visual joke, a counter, a label on a dish, a freeze on a face, a replay. Build it with [graphics.md](references/graphics.md) or your own code.
- **The scripts are tools.** Use them, change `edit.json` freely, or work around them with FFmpeg or Remotion when they cannot do what you want.
- **Solve problems yourself.** Ask the person only for what they alone know or must approve.
- Three things are fixed, because the creator asked for them: captions never overlap, a finished edit keeps its own music, cuts and flashes, and sounds are few and have a reason.

`SKILL_DIR` is the folder of this file. Use `python` on Windows and `python3` elsewhere. If Windows has no Python 3.10 or newer, offer `winget install --id Python.Python.3.12 -e`. Answer in the person's language.

## First run

```
python SKILL_DIR/scripts/setup.py --check
```

If something is missing, run `setup.py` without `--check`. For missing system programs it prints the install commands: ask the person before running those. **Do not install the local transcription on your own**: it is up to 4 GB, and `setup.py --local` is only for a person who asks for it.

You read text and pictures but cannot hear, so something has to turn the speech into text. With a free ElevenLabs key that happens by itself for every video. The person makes one once at https://elevenlabs.io/app/settings/api-keys with the Speech to Text and Sound Effects permissions, and pastes it into `~/.editing-studio/.env` after `ELEVENLABS_API_KEY=`. Open that file for them. Never ask for the key in the chat and never print it. If you already have another way to transcribe, use it and write `words.json` yourself.

## Workflow

1. **Get the footage.** Local files stay where they are. For a link: `scripts/fetch.py URL --out media` (add `--audio` for a song). Make a folder per video and keep `edit.json` in it.
2. **Watch it.** `scripts/sheet.py VIDEO --out sheet.jpg --fps 1`, then open the picture. For more than about 3 minutes use `--fps 0.2`, and look closer at the parts you choose. Know who is in it, where the faces are, and which moments are strong. Then answer one question before anything else: is this a raw recording, or an edit that is already finished? Captions, flashes or music in the picture or the sound mean finished. **Never add music to a video that has music, and never change or cover the flashes, cuts and sounds of a finished edit.** Use `draft.py --finished` and do only what was asked.
3. **Transcribe.** `scripts/transcribe.py VIDEO --lang he`. This writes `VIDEO.words.json`, and `VIDEO.transcript.txt` for reading. Read all of it and fix misheard words, names and slang in `words.json`, without touching the times. Set `"speaker": 2` on another person's words, since each speaker gets a caption color. `"break": true` on a word makes it start a new caption, for when the automatic split sounds wrong.
4. **Pick the style** and read its page: [shorts](references/shorts-style.md) or [edit](references/edit-style.md). The person's word decides: "שורט" or "short" is `shorts`, "אדיט" or "edit" as a noun ("תעשה לי אדיט") is `edit`. The verb "לערוך" (to edit) says nothing about the style, so "אני רוצה לערוך שורט" is `shorts`. If they named neither, a face talking to a camera is `shorts` and gameplay is `edit`.
5. **Draft.** `scripts/draft.py VIDEO --style shorts --out edit.json --music SONG` cuts the silences and places the hook, graphics and sounds. From a long recording, choose the parts yourself with `--keep`: see "From a long recording" in [shorts](references/shorts-style.md). If the person gave no song, ask once whether they have one. Without a song, deliver without music.
6. **Direct it.** The draft is mechanical. Open `edit.json` and make it a real edit: start on the strongest line, delete weak clips, aim every `focus` at the face or the object being discussed, and put effects where something happens. All fields: [edit-json.md](references/edit-json.md).
7. **Check.** Render with `--draft`, make a sheet at 4 fps, and look at every frame of it. Fix each line that says `CHECK`. Read every caption as a viewer would. Go through the checklist below and fix what fails.
8. **Deliver.** Render without `--draft`, give the person the file, and say in a line or two what you did and what they could change.

```
python SKILL_DIR/scripts/render.py edit.json --out test.mp4 --draft
python SKILL_DIR/scripts/sheet.py test.mp4 --out sheet.jpg --fps 4
python SKILL_DIR/scripts/render.py edit.json --out final.mp4
```

`--from 4 --to 8` renders only that part, which is the quick way to check one change.

## Checklist before delivering

- The first second already shows something happening. No greeting, no silence.
- No word ever lies on another word, and captions run without a jump.
- No caption covers a face or the object being shown, and none is spelled wrong.
- Every zoom lands on what the sentence is about, and no head is cut off by accident.
- Flashes and shakes sit on real moments. If everything shakes, nothing does.
- The voice is always clearly louder than the music, and there is only one music track.
- Every sound effect has a reason you can name. When in doubt, take it out.
- The last frame is not a dead pause. End right after the last word, or on the end card with music.

## Cutting to music

`scripts/beats.py SONG` prints the tempo, the beats and the strongest hits. Times are positions in the song, so with `"music": {"start": 12}` a beat at 14.5 lands at 2.5 in the video. Put cuts on beats and the biggest effect on one of the strongest hits.

## Sound effects

Few sounds. In the `edit` style every change of subject gets a flash with the `flash` sound, and nothing else gets an effect unless the person asks: [sounds.md](references/sounds.md). `scripts/sounds.py` makes other sounds with ElevenLabs, and needs a key.

The key is the person's secret. They paste it into `~/.editing-studio/.env` themselves. Never ask for it in the chat, never print it, and never put it in a project folder.

## Custom graphics

For a graphic that does not exist yet, write a Hyperframes composition: see [graphics.md](references/graphics.md). Copy `hyperframes/like` as a start.

## Learning a style

When the person corrects an edit or teaches a rule ("captions always higher", "flash only on jokes"), apply it now, and also save it so that the next video gets it: see [teaching.md](references/teaching.md).

## Rights

Use music and footage the person has the right to publish. When they pick a commercial song, mention once that the platform may mute or claim the video, and that adding it from the platform's own music library avoids this.
