# Water & Fire replay

The source code for this performance is included. Supply the two corresponding recordings locally, without any extra leading silence. The distribution contains no third-party audio or model weights.

| Order | Recording | Original length | Tempo | Grid origin | Shift |
|---|---|---|---|---|---|
| A | אמנון יצחק, נאד נפוח | 192.377 s | 118 | 0.176 s | −2 |
| B | בן צור, אחרית הימים | 160.206 s | 140 | 0.003 s | +2 |

```sh
python "$S" init "A.webm" "B.webm" original-job --profile water-fire
python "$S" run original-job performance --title "מים ואש" --backend metal --height 1080 --fps 60 --mb 30
```

Use the activated environment from setup.md. This preset requires Demucs, Rubber Band and enough space for float WAVs. Duration screening is a sanity check, not a fingerprint. Verify the match by ear. If a recording differs, create a custom job and remap it. The score uses the original grid at 132 BPM, 330 beats, 150 seconds, 9,000 frames. Its fixed cue table expects 60 fps. It ignores custom clip edits in plan.json. For this particular performance edit a working copy of scripts/water_fire/mix.py for the arrangement and cues.py for the visual score. Chapters and the title remain editable. The shared visual engine loads assets/world.metal and assets/screen.swift. The CPU renderer interprets the cue rhythm with simplified visuals.

The original arrangement alternates a question and a reply, gives a break to the instrumental line on beat 128, turns a word into percussion at beat 160 and returns to the opening at beat 304. The shifted harmony centers on D minor. An automatic key detector can favor B minor for A. Use the bass resolutions to review that estimate.

Fresh separations and media encodes can vary between model and encoder versions. Replaying from the same aligned stems isolates that variability. The preset uses av, ao, ad, bv, bo and bd as the aligned WAV basenames. Original bass is replaced by the synthesized bass in this score. The custom mixer can use original bass stems.
