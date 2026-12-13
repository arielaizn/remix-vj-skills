---
name: remix-visuals
description: Create music-reactive VJ visuals from a song or a remix, design beat cues, render a full-length MP4 and review its motion. יצירת VJ מסונכרן למוזיקה.
---

# Reactive VJ

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

Set the visual vocabulary from a concrete song motif. Choose cuts on phrase changes. Let the kick drive short camera movement, lower frequencies shape mass, and the vocal envelope control secondary motion. Preview a quiet entrance and a drop before a long render.

Use `python3 "$S" video MASTER.wav show.mp4 --bpm BPM --height 1080 --fps 60 --backend metal --buses VERSION` on a Metal Mac. For a standalone song omit `--buses` to estimate activity by spectral bands. For a portable rehearsal use `--backend cpu --height 360 --fps 24`. The CPU renderer has a simpler appearance. The [scene format](../remix-vj-studio/references/score.md) describes `--scenes cues.json` and `--offset`.

An [ordered project](../remix-vj-studio/references/order.md) uses first entrances for automatic scene cuts. Compare scenes.json to entries.json before adding custom cuts.

Inspect the horizon, frame edges, transitions and intentional fade. Compare the first drop and a late one to the track. Reduce repeated high-contrast pulses and keep the entire audio tail. Use the delivery skill when the user requests a size cap.
