import numpy as np
import joblib

from pathlib import Path


MODEL_PATH = Path(__file__).resolve().parent / "land_cover_model.pkl"


def load_land_cover_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained model not found. Run train_model.py first."
        )

    saved_data = joblib.load(MODEL_PATH)

    return saved_data["model"], saved_data["features"]


def predict_land_cover(bands, valid_mask=None):

    model, features = load_land_cover_model()

    arrays = {}

    for feature in features:

        if feature not in bands:
            raise ValueError(f"Missing satellite band: {feature}")

        arrays[feature] = np.asarray(
            bands[feature],
            dtype=np.float32
        )

    shape = arrays[features[0]].shape

    if len(shape) != 2:
        raise ValueError("Satellite bands must be two-dimensional.")

    for feature in features:

        if arrays[feature].shape != shape:
            raise ValueError("Satellite band dimensions do not match.")

    if valid_mask is None:
        valid_mask = np.ones(shape, dtype=bool)
    else:
        valid_mask = np.asarray(valid_mask, dtype=bool)

        if valid_mask.shape != shape:
            raise ValueError("Valid mask dimensions do not match.")

    valid_mask &= np.logical_and.reduce([
        np.isfinite(arrays[feature])
        for feature in features
    ])

    predictions = np.full(shape, "invalid", dtype=object)
    confidence = np.zeros(shape, dtype=np.float32)

    valid_indices = np.flatnonzero(valid_mask)

    if valid_indices.size == 0:
        raise ValueError("No valid satellite pixels available.")

    feature_matrix = np.column_stack([
        arrays[feature].ravel()[valid_indices]
        for feature in features
    ])

    predicted_classes = model.predict(feature_matrix)

    probabilities = model.predict_proba(feature_matrix)

    predicted_confidence = np.max(probabilities, axis=1) * 100

    predictions.ravel()[valid_indices] = predicted_classes

    confidence.ravel()[valid_indices] = predicted_confidence

    return {
        "status": "success",
        "predictions": predictions,
        "confidence": confidence,
        "valid_pixels": int(valid_indices.size),
        "total_pixels": int(predictions.size),
        "classes": list(model.classes_),
        "method": "Random Forest land-cover classification"
    }