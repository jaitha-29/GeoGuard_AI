import sys
from pathlib import Path

import numpy as np

# Locate the project-level AI model folder
PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_FOLDER = PROJECT_ROOT / "ml_models" / "land_cover"

if str(MODEL_FOLDER) not in sys.path:
    sys.path.insert(0, str(MODEL_FOLDER))

from predict import predict_land_cover


def analyze_satellite_land_cover(bands, valid_mask=None):

    result = predict_land_cover(
        bands=bands,
        valid_mask=valid_mask
    )

    predictions = result["predictions"]
    confidence = result["confidence"]

    categories = {}

    for category in result["classes"]:

        mask = predictions == category

        pixel_count = int(np.count_nonzero(mask))

        percentage = (
            pixel_count / result["valid_pixels"]
        ) * 100

        categories[category] = {
            "pixels": pixel_count,
            "percentage": round(percentage, 2)
        }

    return {
        "status": "success",
        "total_pixels": result["total_pixels"],
        "valid_pixels": result["valid_pixels"],
        "invalid_pixels": (
            result["total_pixels"] - result["valid_pixels"]
        ),
        "average_confidence": round(
            float(np.mean(confidence[result["predictions"] != "invalid"])),
            2
        ),
        "categories": categories,
        "method": result["method"],
        "warning": (
            "Prototype model trained on synthetic data. "
            "Results require validation using real labelled satellite imagery."
        )
    }