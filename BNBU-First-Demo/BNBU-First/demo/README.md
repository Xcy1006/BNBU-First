# BNBU-First | Campus Lost-and-Found Demo

BNBU-First lets finders publish photos and a pickup location. A student can search with a photo or a Chinese description, browse ranked candidates, and request collection. The final photo search uses fine-tuned YOLOv8s and Chinese-CLIP. Text search uses keyword overlap. Each item appears once even if it has several photos.

## Quick start

1. Open the `demo/` folder. If you need Python, install 64-bit Python 3.11 from [python.org](https://www.python.org/downloads/). On Windows, enable **Add Python to PATH** during installation.
2. On **Windows**, double-click `Start-BNBU.bat`. On an **Apple Silicon Mac**, double-click `Start-BNBU.command`. In a macOS or Linux terminal, run `sh ./startup_scripts/start.sh` from this folder.
3. The launcher opens the browser once the app is ready. If needed, use the local address printed in the terminal. Leave the terminal open while using the demo. Press Ctrl+C to stop it.

The launcher checks for an existing compatible environment, including registered Conda environments, and reuses it when ready. If setup is needed, it installs missing packages into a project-local `.venv-bnbu` and reuses that environment on later runs. Compatible machine-learning packages from an existing base Python or Conda environment can be shared. The model weights and demo data are already included.

## System requirements

| Component | Version |
|---|---|
| Python | 64-bit Python 3.11 recommended. The launcher also accepts 3.12–3.14. |
| Windows | Windows 10 or 11, x86-64 |
| macOS | Apple Silicon with native ARM64 Python, macOS 14 or later recommended |
| Linux | x86-64 or ARM64, glibc 2.28 or later, Python with pip and venv |
| ML libraries | PyTorch 2.11.0, torchvision 0.26.0, Ultralytics 8.4.215, Transformers 4.57.6 |
| Web libraries | FastAPI, Uvicorn, and python-multipart. See [requirements.txt](requirements.txt). |

An NVIDIA GPU is optional for the demo. Internet access is needed if packages have to be installed. The launcher and photo-search path were verified on Windows with Python 3.11.

## Bundled demo assets

The demo archive includes the catalog, item photos, campus map, and two example queries in `query_examples/`. The application creates its local SQLite database on the first launch.

The deployed YOLOv8s weight and Chinese-CLIP model files are included under [retrieval/models/](retrieval/models/).

The item photo credits are recorded in [public demo sources](demo_data/photo_sources.json), [local dataset sources](demo_data/local_dataset_photo_sources.json), [scene photo sources](demo_data/scene_photo_sources.json), and [additional demo sources](demo_data/additional_demo_photo_sources.json).

If setup is interrupted, check access to PyPI and the PyTorch package index and run the launcher again. The browser normally opens at <http://127.0.0.1:8776/>. If that port is occupied, use the address shown in the terminal.

## Suggested walkthrough

Try a Chinese description and the charging-case example in `query_examples/`. Open a result to see the photos and pickup location. Then publish a new item with two photos and test that one item card represents both views. The first photo search also loads the models and may take longer.

## Source layout

- `backend/`: HTTP endpoints, SQLite storage, keyword search, photo search, and collection workflow.
- `frontend/`: HTML, CSS, browser scripts, and map interaction.
- `retrieval/`: detection, image encoding, cosine scoring, and grouping by item ID.
- `startup_scripts/`: environment setup, port selection, and browser startup.
- `demo_data/`: the seed catalog and item photos. SQLite creates its database here at startup.
- `query_examples/`: example photos for trying the searches.

The interface retains its Chinese labels and keyword matching. Localized strings use standard Unicode escapes or HTML character references in this source submission.
