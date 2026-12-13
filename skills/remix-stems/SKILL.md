---
name: remix-stems
description: Extract vocals, drums, bass and other instruments with Demucs and prepare time-aligned stems for mashups. הפרדת שירה, תופים, בס וליווי.
---

# Remix Stems

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

Use [setup](../remix-vj-studio/references/setup.md) for the isolated Demucs runtime. Run `python3 "$S" init A B C JOB --stems --bpm BPM` or `python3 "$S" separate JOB` on an initialized project. Pass every input before JOB in [supplied order](../remix-vj-studio/references/order.md). The separator reads all source IDs from the plan. A separate call adds files only. Update the plan's source keys to use the stems.

Look under JOB/separated/htdemucs/<id>/ for vocals.wav, bass.wav, other.wav and drums.wav. Solo a sustained note and a consonant-rich phrase. Compare their sum against the original before attributing clicks or timing errors to separation. Skip stretches that introduce audible doubling or use a short full-mix fill. Select a fresh job for another model run.

Set original BPM, grid offset in seconds and semitone shift in plan.json. The mixer uses Rubber Band R3 for the pitched parts, preserves vocal formants and skips pitch shifting on drums. Inspect timing on the warped version at both ends.
