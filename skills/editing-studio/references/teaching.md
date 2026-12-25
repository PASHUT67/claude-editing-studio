# Teaching the studio

## Where a lesson goes

| The lesson is about | Save it in |
|---|---|
| A number, color, font, trigger word or sound | the style's JSON file |
| Taste or judgment ("flash only on jokes") | the style's notes |
| A new graphic | a new folder in `hyperframes/` |
| A new effect | `effects` in `engine/src/ClipView.tsx`, and a line in `edit-json.md` |

**Someone who uses the skill** saves their own version in `~/.editing-studio/styles/`, which a skill update does not touch. A file with the name of a shipped style changes it, and only the differences are needed:

```json
{"extends": "shorts", "captions": {"y": 0.65, "colors": ["#ffe600"]}}
```

Their taste notes go in `~/.editing-studio/styles/NAME.md`. Before every edit, check whether that file exists for the chosen style and follow it: it wins over the page in `references/`.

**Someone who develops the skill itself**, in its own repository, changes `styles/` and `references/` there.

## Learning from an example video

1. Download it with `scripts/fetch.py`, or take the file.
2. `scripts/sheet.py VIDEO --fps 2`, and look at every sheet. Then the fast parts again with `--fps 30 --start 5 --end 5.9`: transitions are only visible frame by frame.
3. Note what repeats: how long clips last, where captions sit, how many words, colors, how zooms move, what happens on a cut, and which words bring a graphic.
4. Write a style: copy the nearest JSON file, change the values, and describe the rest in a page like `shorts-style.md`.
5. Make a short test edit in the new style, put its sheet next to the example's, and fix the differences.

Learn the technique from an example. Do not copy its footage, logo or music.
