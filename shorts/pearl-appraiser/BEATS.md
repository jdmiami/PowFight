# The Pearl Appraiser — six-second beat sheet

Format: 1080×1920 vertical, 30 fps, 180 frames, exactly 6.000 s.

| Time | Beat | Visible action | Camera cue | Caption |
|---|---|---|---|---|
| 0:00–0:01 | SETUP | Appraiser leans over the open oyster on a velvet pad, peers through his monocle, smile grows. | Wide two-shot (appraiser + shell), slow drift in. | `A perfect` |
| 0:01–0:02 | EXPECTATION | Contented nod. Star glint flashes on the pearl (1.15 s). | Push-in toward the pearl begins (ease-in). | `A perfect pearl.` |
| 0:02–0:03 | CLUE | Pearl fills the frame. A thin curved seam draws across it and starts to part. | Fast push to extreme close-up (2.0–2.35 s), then slow creep. | `Then it` |
| 0:03–0:04 | REVEAL | Seam opens into an amber eye (3.0–3.25), darts up to the appraiser (3.3), blinks (3.6–3.78), holds. | Locked extreme close-up, slow creep. | `Then it` + `looked back.` at 3.30 s (on the eye dart) |
| 0:04–0:05 | REACTION | Jaw drops, hands fly up, monocle pops loose. **Biggest SFX hit at 4.12 s.** | Snap pull-back to wide (4.0–4.22), impact shake. | hold `Then it looked back.` |
| 0:05–0:06 | BUTTON | Monocle bounces on the desk (5.00 / 5.33 / 5.55 / 5.70) and settles. Appraiser and pearl stare at each other. | Locked wide, tiny drift. | clears at 5.70 s |

## Build

`./build.sh` renders `scene.html` frame-by-frame with Playwright, synthesizes `sfx.py`, and muxes `pearl-appraiser.mp4` with ffmpeg (~1 min).

## v2 (current): AI-generated shots

`v2/pearl-appraiser-v2.mp4` replaces the canvas version. Keyframes come from FLUX.1 Krea / Kontext (`v2/keys/`), are animated with Wan 2.2 image-to-video and first/last-frame (`v2/clips/`), then `v2/edit.py` re-times, crops, interpolates (16→48 fps), upscales to 1080×1920 and captions them. `v2/build.sh` rebuilds it (~2 min).

| Out time | Source | Notes |
|---|---|---|
| 0.00–2.00 | `a_smile` | He leans in and smiles; glint at 1.10–1.6 s; digital push toward the pearl from 0.9 s. |
| 2.00–3.05 | `b_open` | Macro pearl; seam appears ~2.45 s and opens into the eye by 3.0 s. |
| 3.05–4.00 | `b2_blink` | Eye holds, blinks 3.50–3.72 s, then stares up at him. |
| 4.00–5.45 | `c_react` (patched) | Whip pull-back (4.0–4.2 s, motion-blurred); jaw drops (hit at 4.12 s); monocle pops at 4.33 s, lands 4.60 s; hands slap cheeks 4.74 s. |
| 5.45–6.00 | `d_stare` | He and the pearl stare at each other; caption clears at 5.70 s. |
