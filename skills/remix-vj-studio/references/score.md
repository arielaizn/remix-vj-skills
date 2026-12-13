# Score and scene format

All positions are zero-based quarter-note beats unless a field explicitly says seconds. The mixer uses a constant grid and the starter assumes 4/4. For rubato material slice shorter phrases around verified anchors, or prepare a tempo-mapped source before import.

```json
{
 "profile":"custom", "bpm":128, "beats":16,
 "sources":{
  "a":{"bpm":120,"offset":0.16,"shift":-1},
  "b":{"bpm":132,"offset":0.04,"shift":1}
 },
 "clips":[
  {"source":"a.vocals","role":"vocal","start":32,"at":0,"beats":8,"db":-16,"echo_db":-16},
  {"source":"b.other","role":"music","start":8,"at":0,"beats":16,"db":-20,"hp":145},
  {"source":"b.vocals","role":"vocal","start":16.25,"at":8.25,"beats":7.5,"db":-16,"pan":0.05}
 ],
 "drums":[{"at":4,"beats":12,"db":-7}],
 "bass":[{"at":4.5,"beats":0.46,"midi":38,"db":-11}],
 "chapters":[{"beat":0,"title":"פתיחה","body":"המנגינה פותחת את השיחה."},{"beat":8,"title":"תשובה"}],
 "scenes":[[0,0,0,0.84,1.12,0],[8,3,1,1.14,0.95,1]]
}
```

- Source offset is the time in original seconds of chosen beat zero. Source start time is offset + start × 60 / source BPM. The first sample after warping is at that time multiplied by source BPM / target BPM. Fractional positions preserve consonants and pickups. The detected phase is a suggestion. Review it on a click. For 2× or half-time interpretations update the plan and the clip lengths together.
- Use a source ID such as a, b, c or aa for a full mix. For three or more inputs see [ordered projects](order.md) for source_order and entrance checks. After separation append .vocals, .bass, .drums or .other. The output role is vocal, bass, drum or music. A clip window must fit the source and the destination. Source shift is in semitones. Leave the key unchanged when the parts do not require a shared harmonic bed.
- Clip db is the approximate RMS target before ducking and limiting. Synth drum and bass db are relative gain. Optional clip controls include pan in −1 to 1, hp and lp in hertz, fade_in and fade_out in seconds, reverse as a boolean and echo_db relative to the clip. Three diminishing taps repeat every 0.75 beat. Keep the master gain conservative.
- The drum grid uses whole beats. Each bass event is a single note. Anchor the root from the bass, then change with the chords. Recheck with the original bass muted.
- Scene rows are [start beat, world, grade, start zoom, end zoom, variation]. Use increasing beats beginning at zero, zoom around 0.7–1.4, and variations 0–3. Worlds 0–5 are eclipse, corridor, chrome, rosette, plasma and causeway. Grades 0–4 are ice, gold, ice/fire, violet and crimson. A standalone `--scenes` file contains just the array of rows. Without bus envelopes, energy in four frequency bands is a visual approximation of performance activity.
- Chapters are ordered objects with beat, title and optional body. The first chapter is at beat zero. Use the timestamp of the new arrangement, even when describing a source recording. The map includes playable audio and local stills.

Use a new render directory for each revision. The custom mixer is an in-memory stereo bounce for edits up to 15 minutes. For long projects use multiple section renders. The compact encoder is intended for a conventional SDR video with audio or a supplied, matching audio master. Check playback in the intended player.

All six distinct worlds require the Metal backend. The CPU fallback uses one procedural pattern whose color, zoom and geometry change with the scene parameters.
