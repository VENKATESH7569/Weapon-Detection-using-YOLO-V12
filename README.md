# Weapon Detection with YOLO

A computer vision demonstration with a Flask interface for image and webcam detection. The application loads an Ultralytics YOLO model and supports gun, knife, rifle, and shotgun classes.

## Features

- Image upload and webcam detection.
- Account and detection-history routes.
- Optional Gemini image analysis with a YOLO fallback.
- Configurable confidence and overlap thresholds.

## Run locally

```bash
git clone https://github.com/VENKATESH7569/Weapon-Detection-using-YOLO-V12.git
cd Weapon-Detection-using-YOLO-V12
python -m venv .venv
```

Activate the environment and install dependencies:

```bash
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:5000](http://localhost:5000). The application expects weights at `model/best.pt`.

## Configuration

Set environment variables before starting:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Stable Flask session secret; a random value is used when unset |
| `GEMINI_API_KEY` | Optional key for Gemini image analysis |
| `GEMINI_API_KEYS` | Optional comma-separated list, used instead of the single key |
| `GEMINI_MODEL` | Optional model override |

Environment files are ignored by Git, but are not automatically loaded by the application. Set values in your shell or deployment environment. With no Gemini key, the existing analysis helper falls back to YOLO.

## Repository guide

- `app.py`: initialization and Flask entry point.
- `config.py`: paths, thresholds, and environment settings.
- `routes/`: authentication, detection, and history endpoints.
- `services/`: inference, webcam, and optional Gemini integration.
- `weapon-yolov12.ipynb`: modeling notebook.
- `samples/`: example images.

## Project status

This is a demonstration, not a validated safety system. Detection can produce false positives and false negatives. The local entry point enables debug mode; deployment requires separate configuration and evaluation.

## Credential maintenance

Keys previously committed to this repository must be revoked or rotated with their provider. Removing them from the current files does not remove them from Git history.
