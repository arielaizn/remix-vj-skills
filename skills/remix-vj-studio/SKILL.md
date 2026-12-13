---
name: remix-vj-studio
description: Produce a remix of two or more recordings or links, including ordered mashups of three or more songs, editable scores, synchronized VJ, compact exports and listening maps. רמיקס משני שירים, משלושה שירים ומעלה לפי סדר הקישורים, עם וידאו מסונכרן.
---

# Remix & VJ Studio

Use the bundled `scripts/studio.py` with Python 3.11+. Set `S` to its absolute path and keep jobs outside the installed skills.

1. Run `python3 "$S" doctor` and consult [setup](references/setup.md) for missing dependencies. Rehearse offline with `python3 "$S" demo OUT --tracks 3 --height 360 --fps 24 --backend cpu`.
2. Preserve the supplied sequence, including repetitions. Pass each quoted path or individual URL as a separate argument before the new job folder. For example, use `python3 "$S" init A B C D JOB --bpm 128 --stems`. Omit `--stems` for stereo cuts. An inaccessible input keeps its slot. Resolve the missing recording before continuing.
3. Read every analysis and audition each pickup, hook and handoff. For three or more inputs follow [ordered projects](references/order.md). Edit JOB/plan.json with the [score format](references/score.md). Build musical replies between adjacent songs and keep first appearances in the requested order. Reprise earlier material where it works. The user determines style and duration.
4. For audio only use `python3 "$S" mix JOB OUT` followed by `mp3`. For a full delivery run `python3 "$S" run JOB OUT --title TITLE --height 1080 --fps 60 --mb 30`, adjusting options to the request. Use fresh version folders. A full run includes WAV, two MP3s, VJ with sound, compact video, listening guide and QA report.
5. Check each entrance against the supplied list and listen across the boundaries. Inspect motion, duration, byte count and audio offsets for requested videos. State consequential substitutions or approximations. Publishing is a separate action.

The [Water & Fire replay](references/water-fire.md) is exclusive to its original two recordings. The six related skills cover intake, stems, arrangement, visuals, delivery and listening maps.
