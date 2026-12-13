---
name: remix-arrange
description: Design an ordered multi-song mashup, cut or re-pitch vocal phrases, program percussion and bass, automate ducking and bounce a master with reactive envelopes. עריכת רמיקס ויצירת דרופ.
---

# Remix Arrangement

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

Read [the editable score](../remix-vj-studio/references/score.md). Use `init` to prepare a job if needed. Build from verified downbeats. Preserve pickups with fractional beat positions. Prefer a lead voice and an answering instrument when two lyrics compete. For three or more songs preserve first entrances in [input order](../remix-vj-studio/references/order.md). Vary the energy within sections and let an earlier hook return after its entrance. Compare entries.json with the request and listen to every handoff.

Test every transition with one layer muted, then audition it in mono. Keep a shared bass center where the harmonies agree. Offset or silence a competing bass. Avoid pitch-correcting percussion. Vary a repeated cut by timing, volume, pan or filtering and check the last syllable at normal speed.

Run `python3 "$S" mix JOB VERSION`. The output includes remix.wav and four 30 Hz envelopes. Keep the matching envelope set for visuals. Check peak and loudness with `ffmpeg -i VERSION/remix.wav -af ebur128=peak=true -f null -`. Reduce gain and bounce again if the encoded master distorts. Recheck with the final codec.
