# BNBU-First Model

This folder contains the final seven-class YOLOv8s pipeline, its test code, and the original and prepared datasets used in the project.

| Folder | Contents |
| --- | --- |
| original_data/ | The original detector photos and annotations. The retrieval_benchmarks/ subfolder preserves sources used in the report. |
| training_dataset/ | The final frozen split with 4,417 training, 554 validation, and 553 held-out test images. |
| evaluation_data/ | The 33 annotated public photos used to test the final detector. |
| training_code/ | Data preparation and final YOLOv8s training code. |
| evaluation_code/ | Held-out and public-photo evaluation for the final detector. |
| data_preparation_metadata/ | Split anchors and the frozen annotation override used to rebuild the final dataset. |
| checkpoints/final/ | The final YOLOv8s checkpoint used for the demo and tests. |
| final_test_results/ | Recorded metrics for the 553-image held-out test and the 33-photo public test. |

Read the [training guide](training_code/README.md) for environment setup and training commands, and the [evaluation guide](evaluation_code/README.md) to evaluate an existing checkpoint. Run the documented commands from the [directory containing `model/`](../).
