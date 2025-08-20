# Nostalgia Crazy Video Remix Generator (Python, PyQt5 + MoviePy)

A playful desktop app that chops up your video into glitchy, VHS-flavored, Windows-7-era chaos with CRT scanlines, RGB splits, stutters, reverses, and zooms.

## Features
- Random rapid-fire cuts, reverses, speed ramps, and stutters
- CRT / scanline overlay, VHS noise, RGB split, chroma shift
- Optional timestamp + title text overlay
- Reproducible runs with a random seed
- Simple PyQt5 GUI with progress and logs

## Requirements
- Python 3.9+ recommended
- **FFmpeg** installed and available in PATH (MoviePy depends on it)
- Windows/macOS/Linux supported

## Install
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
python -m app.main
```

## Tips
- If you get audio/video codec errors, make sure FFmpeg is installed and up-to-date.
- Use the same **Seed** to reproduce the same remix.
- Turn **Chaos** up for more frequent and intense effects.
- This project aims for fun, fast results over perfect fidelity. Feel free to tweak `app/remix.py` and `app/effects.py` to taste.
