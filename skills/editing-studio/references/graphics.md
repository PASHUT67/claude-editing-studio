# Making a new graphic with Hyperframes

A graphic is a folder with an `index.html`: HTML and CSS, animated by one paused GSAP timeline. It is rendered to a video with transparency and placed over the edit.

1. Copy `SKILL_DIR/hyperframes/like` to a folder next to `edit.json`, for example `gfx/counter`.
2. Change the drawing and the timeline. Rules that must hold:
   - the root has `data-composition-id="main"`, `data-start`, `data-duration`, `data-width` and `data-height`
   - every timed element has `class="clip"`, `data-start` and `data-duration`
   - the timeline is `gsap.timeline({ paused: true })` and is registered on `window.__timelines["main"]`
   - no `Math.random()`, `Date.now()` or timers: every frame must come out the same each time
   - `html` and `body` have a transparent background
   - values that change between videos are declared in `data-composition-variables` and read with `window.__hyperframes.getVariables()`
3. Check it: `npx hyperframes@0.10.69 lint gfx/counter`.
4. Use it: `{"type": "hyperframes", "template": "gfx/counter", "at": 3, "duration": 1.4, "vars": {"color": "#ff0055"}}`.

A 1080 pixel wide graphic fills the width of the video. `scale` and `x`/`y` place it. The render is cached until a file or a variable changes.

Good motion is fast in and soft out: 0.1 to 0.2 seconds to enter with a small overshoot, then still, then a quick exit. Reference: `npx hyperframes@0.10.69 docs gsap`.
