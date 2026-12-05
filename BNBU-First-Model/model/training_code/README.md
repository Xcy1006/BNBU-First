# Final YOLOv8s training

The final detector was trained with 512-pixel input, batch size 16, seed 42, a 100-epoch cap, and early-stopping patience of 12. The validation mAP50-95 selected the retained checkpoint.

Use Python 3.11 and a compatible NVIDIA GPU. The recorded run used Python 3.11.18, PyTorch 2.11.0 with CUDA 12.8, torchvision 0.26.0, and Ultralytics 8.4.215. Create and activate a virtual environment. Run the commands below from the [directory containing `model/`](../../).

    python -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
    python -m pip install -r model/training_code/requirements.txt

The packaged training dataset uses [`data.yaml`](../training_dataset/data.yaml). To rebuild it from the original photos and annotation files, use a new output directory.

    python -m model.training_code.prepare_data --output model/rebuilt_training_dataset

The preparation metadata records the exact frozen training label for earbud_case_0276.jpg. The original JSON has a case box only, while the frozen label includes two earbud boxes.

Place the original pretrained YOLOv8s starting weight at model/checkpoints/pretrained/yolov8s.pt. The training entry verifies its SHA-256 before starting. Then run:

    python -m model.training_code.train

The training command saves its results under model/runs/detector/ and evaluates the validation-selected checkpoint on the held-out split. The bundled final model for immediate testing is in model/checkpoints/final/.
