# Final detector tests

The packaged checkpoint is [`yolov8s.pt`](../checkpoints/final/yolov8s.pt). The final tests used 553 held-out images and 33 separately annotated public photos. Run these commands from the [directory containing `model/`](../../) after installing the detector requirements listed in the [training guide](../training_code/README.md).

    python -m model.evaluation_code.detector --weights model/checkpoints/final/yolov8s.pt --device cpu --output model/runs/evaluation/final-test
    python -m model.evaluation_code.public_cases --weights model/checkpoints/final/yolov8s.pt --device cpu --output-dir model/runs/evaluation/final-public

Use a CUDA-enabled PyTorch installation and pass --device 0 to evaluate on an NVIDIA GPU. For CPU tests on Windows or Linux, install PyTorch 2.11.0 and torchvision 0.26.0 from the official PyTorch CPU index.

The [recorded results](../final_test_results/) identify the same checkpoint that ships with this submission.
