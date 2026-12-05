# BNBU-First

BNBU-First is a campus lost-and-found system. Finders post photos and pickup locations. Owners search with a photo or a Chinese description. Photo search uses YOLOv8s and Chinese-CLIP, and text search uses keyword matching.

## Download and run

Both original submission archives are available in the [course submission release](https://github.com/Xcy1006/BNBU-First/releases/tag/course-submission).

1. Download `BNBU-First-Demo.zip` for the runnable demo, including the full Chinese-CLIP and YOLOv8s weights. Extract it into a new directory. On Windows, open the resulting `BNBU-First-Demo` folder and double-click `Start-Demo.bat`. See the guide below for macOS or Linux.
2. Download and extract `BNBU-First-Model.zip` for the original photos and annotations, prepared training split, public-photo evaluation set, checkpoint, and training and evaluation code. The unpacked archive preserves the structure described below.

## Source code in this repository

| Component | Repository source | Setup and execution |
| --- | --- | --- |
| Demo | [Web application and retrieval source](BNBU-First-Demo/BNBU-First/demo/) | [Demo guide](BNBU-First-Demo/BNBU-First/demo/README.md) |
| Model | [Training and evaluation source](BNBU-First-Model/model/) | [Model guide](BNBU-First-Model/model/README.md) |

The source tree includes the project code, small demo assets, detector checkpoints, and test metrics. The release archives provide the full data and model files used with this source.

| Dataset or result | Path in the extracted model archive |
| --- | --- |
| Original photos and annotations, including retrieval benchmarks | `BNBU-First-Model/model/original_data/` |
| Prepared dataset of 5,524 images and labels | `BNBU-First-Model/model/training_dataset/` |
| 33 annotated public photos for detector evaluation | `BNBU-First-Model/model/evaluation_data/` |
| Final model metrics | `BNBU-First-Model/model/final_test_results/` |
