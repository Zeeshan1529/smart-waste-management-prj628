# Machine Learning Module - PRJ_628

## Waste Image Classification

The system uses a fine-tuned ResNet-18 V2 model
to classify waste images into six categories:

- Cardboard
- Glass
- Metal
- Paper
- Plastic
- Trash

## Dataset

- Dataset: TrashNet
- Total images: 2527
- Training images: 2021
- Validation images: 253
- Testing images: 253

## Training Configuration

- Architecture: ResNet-18
- Framework: PyTorch
- GPU: NVIDIA Tesla T4
- Image size: 224 x 224
- Batch size: 32
- Training epochs: 25
- Best epoch: 19
- Optimizer: AdamW
- Loss: Weighted CrossEntropyLoss
- Scheduler: CosineAnnealingLR

## Model Performance

| Metric | V1 | V2 |
|---|---:|---:|
| Test Accuracy | 63.64% | 92.49% |
| Macro Precision | 57.96% | 91.23% |
| Macro Recall | 54.19% | 91.59% |
| Macro F1-score | 53.67% | 91.34% |

Best V2 validation accuracy: 92.09%.

Recorded test accuracy improvement:
28.85 percentage points.

## Model Integration

The active model is integrated with the backend
image classification API and the frontend
Waste Vision interface.

Low-confidence predictions are flagged for
human review.

## Directory Structure

- models/: Active production model
- reports/: Current evaluation metrics
- model_v2/: V2 training exports
- notebooks/: Google Colab training notebook
- backup_original/: Original V1 backup
- legacy_v1/: Future legacy training outputs

## Waste Generation Forecasting

The project also includes a waste generation
forecasting interface based on ward information,
temporal features and recent collection patterns.

## Limitations

The classifier is trained on six waste categories.
Unfamiliar objects, mixed waste and challenging
lighting conditions may reduce prediction accuracy.

Real-world accuracy requires further evaluation.
