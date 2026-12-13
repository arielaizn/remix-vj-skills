# Runtime

Use a Python 3.11 or newer interpreter. Create a venv outside the source and keep it for later sessions. The distribution includes requirements.txt at the root. The runtime libraries are NumPy, SciPy and SoundFile. PyYAML supports packaging validation.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
S="$PWD/skills/remix-vj-studio/scripts/studio.py"
python "$S" doctor
```

FFmpeg and FFprobe need to be on PATH. Use a build that provides libx264, libmp3lame and AAC. For media links add yt-dlp and an appropriate JavaScript runtime. For tempo or pitch changes add the Rubber Band CLI with R3 support. Example on macOS with Homebrew available:

```sh
brew install ffmpeg rubberband yt-dlp deno
```

The Metal path requires macOS, Swift command-line tools, an available Metal device and FFmpeg with h264_videotoolbox. Run a short test before a full session. Use `--backend cpu` on another platform or without GPU access. The portable version uses a 480×270 procedural light pattern scaled to the requested output, with no Metal dependency. For the six original scenes use Metal.

## Optional separation

A separate Python 3.11 or 3.12 environment avoids mixing model dependencies into the editor. If a working environment exists, set DEMUCS_PYTHON to its interpreter.

```sh
python3.12 -m venv .venv-demucs
.venv-demucs/bin/python -m pip install 'numpy<2' 'torch==2.5.1' 'torchaudio==2.5.1' 'demucs==4.0.1' soundfile
export DEMUCS_PYTHON="$PWD/.venv-demucs/bin/python"
"$DEMUCS_PYTHON" -m demucs --help
```

The first inference can fetch the htdemucs checkpoint. Budget disk space for uncompressed multitracks. DEMUCS_DEVICE defaults to cpu. If an accelerator fails, repeat only separation in a fresh job with the CPU. For the offline demo no model, downloader or stretch tool is needed.

Only the installer writes to a requested skills directory. The media commands use the project, render and temporary paths. Installer scripts do not modify PATH, install system tools or publish media.
