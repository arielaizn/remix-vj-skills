---
name: remix-vj-studio
description: Produce a complete two-song remix from local audio or user-specified links, from musical analysis and editable arrangement through an audio-reactive video, compact exports and a listening map. יצירת רמיקס משני שירים עם וידאו מסונכרן.
---

# Remix & VJ Studio

Use the bundled `scripts/studio.py` with Python 3.11+ and an empty project path. In command examples, set `S` to the absolute path to that script. Keep outputs and inputs outside the installed skills.

1. Run `python3 "$S" doctor` and read [setup](references/setup.md) if a dependency is missing. The offline rehearsal is `python3 "$S" demo OUT --height 360 --fps 24 --backend cpu`.
2. Prepare a real session with `python3 "$S" init A B JOB --bpm BPM --stems`. Use the source files or URLs the user supplied. Use the full-track option without `--stems` for a rough DJ edit or when appropriate to the material.
3. Read both analysis reports and audition the hook, pickup and transitions. Edit JOB/plan.json using the [score format](references/score.md). The generated four-section plan is a sketch. Develop at least one real musical interaction, such as a reply to a vocal pause or a reharmonized motif. Let the request determine style and length.
4. Run `python3 "$S" run JOB OUT --title TITLE --height 1080 --fps 60 --mb 30` with the requested size and format choices. Use a fresh version folder for revisions. The job produces the master, two MP3s, VJ with sound, compact video, listening guide and QA report. For a narrower brief call the relevant stage from `--help`.
5. Listen to transitions, inspect moving frames and check the reported byte count, duration and audio offsets before linking the requested files. Identify approximations and build choices that matter to the listener. Keep publishing separate from local production.

The matching 150-second replay has its own [Water & Fire score](references/water-fire.md). Use it only for those exact recordings. The six related skills cover intake, stems, arrangement, visuals, delivery and listening maps.
