---
name: remix-intake
description: Import a recording or an authorized media URL, convert to stereo WAV or MP3 and estimate tempo, phase, tonal centers and energy before editing. הורדה, המרה וניתוח שירים.
---

# Remix Intake

Set `S` to the absolute path of [studio.py](../remix-vj-studio/scripts/studio.py) in the sibling skill. See [dependencies](../remix-vj-studio/references/setup.md).

- For a list, use `python3 "$S" init A B C JOB --bpm BPM` with all paths or URLs before JOB. Retain [input order](../remix-vj-studio/references/order.md), including repeated positions. Match each title with its ID and analysis report.
- Convert with `python3 "$S" ingest SOURCE clean.wav`. Local paths and individual HTTP(S) media links are accepted. URL input needs yt-dlp. Preserve the original, avoid playlists, and use a local copy if access is unavailable.
- For an MP3, run `python3 "$S" mp3 clean.wav song.mp3 --kbps 128`. A higher output bitrate cannot restore missing source detail.
- Run `python3 "$S" analyze clean.wav analysis.json`. Compare tempo_options at half and double time. Check the estimated phase against repeated kicks and the first downbeat of a full phrase. Pulse phase does not encode the bar number.
- The key_options scores are correlations. Check the top alternatives against stable bass notes, the resolving chord and isolated instruments. A close result warrants a tentative label. Cross-check the eight-second RMS and pitch windows against audible entrances and breaths.
- Give the arranger the verified BPM, offset in original seconds, hook timestamps, and feasible transposition per track.
