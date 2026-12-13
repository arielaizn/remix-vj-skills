---
name: remix-listening-map
description: Build an offline interactive Hebrew listening map from a mix, its video and beat-based chapter notes. מפת האזנה עם פרקים, צורת גל ונגן מקומי.
---

# Remix Listening Map

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

Use `python3 "$S" map MASTER.wav VJ.mp4 PLAN.json LISTEN.html --title TITLE`. The input plan requires only bpm and chapters. For [ordered projects](../remix-vj-studio/references/order.md) use the rendered plan.json so chapter times follow edited entrances. Match every song title to the original list. See [score format](../remix-vj-studio/references/score.md). Start at beat zero, order entries chronologically and write the title and body of each cue in Hebrew. Mention an audible decision or source detail rather than abstract excitement. Distinguish original-source timings from remix timings.

The page embeds an MP3, waveform and sampled stills with no server. Open it locally, seek from the first section to a late drop and check that title, art and playback position change together. Verify the mobile width. The HTML contains audio, so treat distribution like sharing the mix.
