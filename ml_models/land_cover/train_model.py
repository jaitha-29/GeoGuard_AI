import numpy as np
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


def generate_training_dataset(samples_per_class=1000):

    rng = np.random.default_rng(42)

    land_classes = {
        "vegetation": [0.75, 0.15, 0.10, 0.15],
        "water": [0.10, 0.05, 0.02, 0.02],
        "built_up": [0.20, 0.30, 0.25, 0.35],
        "bare_soil": [0.25, 0.30, 0.35, 0.30],
        "agriculture": [0.55, 0.20, 0.15, 0.20],
        "road": [0.15, 0.25, 0.20, 0.30]
    }

    feature_names = ["B03", "B04", "B08", "B11"]
    records = []

    for land_class, means in land_classes.items():

        for _ in range(samples_per_class):

            values = rng.normal(
                loc=means,
                scale=0.04,
                size=4
            )

            values = np.clip(values, 0, 1)

            record = dict(zip(feature_names, values))
            record["land_class"] = land_class

            records.append(record)

    return pd.DataFrame(records)


def train_land_cover_model():

    project_dir = Path(__file__).resolve().parent

    dataset_path = project_dir / "training_data.csv"
    model_path = project_dir / "land_cover_model.pkl"

    if not dataset_path.exists():
        raise FileNotFoundError(
            "Training dataset not found. Run train_model.py first to generate it."
        )

    dataset = pd.read_csv(dataset_path)

    features = ["B03", "B04", "B08", "B11"]

    X = dataset[features]
    y = dataset["land_class"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    joblib.dump(
        {
            "model": model,
            "features": features,
            "classes": list(model.classes_)
        },
        model_path
    )

    print("\nGEO GUARD AI - MODEL TRAINING")
    print("--------------------------------")

    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))

    print("Model accuracy:", round(accuracy * 100, 2), "%")

    print("\nClassification report:")
    print(classification_report(y_test, predictions))

    print("Model saved:", model_path)


if __name__ == "__main__":

    train_land_cover_model()