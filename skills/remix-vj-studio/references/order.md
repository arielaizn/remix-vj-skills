# Ordered projects

Supply two or more recordings as positional arguments. Put the job path last, followed by flags. Keep the list exactly as supplied, even when a file repeats. The command accepts a mix of local paths and individual HTTP(S) media URLs. Quote URLs in the shell. The examples assume you set `S` to the absolute path of `scripts/studio.py`.

```sh
python3 "$S" init "first.wav" "second.wav" "third.wav" jobs/three --bpm 129
python3 "$S" init "4.wav" "1.wav" "2.wav" "1.wav" jobs/four --stems \
  --bpm 126 --source-bpms 126 124 128 124 --offsets 0.21 0.07 0.11 0.07 --shift 1 0 -1 0
```

Each optional vector needs one value per input, including repeated recordings. Omit a vector entirely for tempo estimation, phase estimation or zero transposition. Transposition is in semitones. The first argument becomes `a.wav`, the second `b.wav`, then `c.wav` through `z.wav`, `aa.wav`, `ab.wav` and so on. Each ID has an independent `<id>.analysis.json`. The plan records IDs only. Keep a working list of the titles and replace the generated chapter labels as you edit.

## Arrange the entrances

For three or more songs, `source_order` is the reference list. A source enters with its earliest scheduled clip, including any isolated drum, bass or vocal. Every ID must appear and each first appearance must be strictly later than the last. Multiple layers of one source may start together. A response from A under C is fine after A and B have appeared. A pickup from C ahead of B would change the order. The mixer checks the timeline independently of JSON object and clip order.

The starter takes the first grid-aligned phrase of each song, up to 64 beats. It reserves a bar for transitions and needs eight usable beats per source. A full-mix edit overlaps neighboring recordings for two or four beats. With stems the outgoing accompaniment overlaps the next entrance while the lyrics and bass change hands. Shorten long vocal tails, choose a clean pickup and listen through each handoff. Replace early silence or a weak intro by moving the source `start` to the hook while preserving `at`. For distinct tempos, test equivalent half-time or double-time grids before stretching a voice. The [score](score.md) uses a single master grid and a 15-minute limit per render.

The original two-song command keeps its four-section sketch. Existing two-song scores and the dedicated Water & Fire profile remain usable.

## Verify a revision

```sh
python3 "$S" mix jobs/three versions/check
python3 "$S" run jobs/three versions/final --backend cpu --height 360 --fps 24 --mb 30
```

- Read `entries.json` for first clip beats and seconds. Confirm by ear that an intended hook is audible. A silent lead-in still has a scheduled time.
- The first chapter opens at beat zero. A chapter with `"entry":"b"` follows B when its pickup moves. Remove `entry` for a fixed beat. Preserve chronological order when adding breaks. Use the rendered `plan.json` for a standalone listening map.
- Unless you supply explicit scene rows, a full ordered run saves `scenes.json` and changes worlds at the entrances. Add more cuts for long phrases in the score. Compare the chapters and cuts with the `entries` array in `qa.json` and the actual audio.
