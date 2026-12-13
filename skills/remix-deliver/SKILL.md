---
name: remix-deliver
description: Create lightweight MP3 copies, encode size-limited MP4 files with two-pass H.264 and verify playback, audio alignment and byte limits. דחיסת סרטון לגודל מוגדר ובדיקת סנכרון.
---

# Remix Delivery

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

Run `python3 "$S" compact FULL.mp4 SHARE.mp4 --mb 30 --audio MASTER.wav`. Omit `--audio` if the video carries the best available audio. A separate audio file must match the video timeline. The size limit uses decimal megabytes. The encoder reserves container overhead, tries at most three rate choices and publishes the file after full decode and size checks. If the budget is infeasible, report the reason and preserve the full edit.

For audio use `python3 "$S" mp3 MASTER.wav LIGHT.mp3 --kbps 128` or choose the requested rate. Verify with `python3 "$S" check SHARE.mp4 --mb 30 --reference MASTER.wav`. A reference must be the same mix. Offsets are estimated by correlation at up to four audible windows. Check an early and a late cue visually as well. Report actual bytes, frame size, frame rate and duration. Deliver a new path instead of overwriting the master.
