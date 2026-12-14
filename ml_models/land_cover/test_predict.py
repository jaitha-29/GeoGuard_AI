import numpy as np

from predict import predict_land_cover


print("\nGEO GUARD AI - LAND COVER PREDICTION TEST")
print("------------------------------------------")

# Create sample satellite spectral data
height = 100
width = 100

rng = np.random.default_rng(42)

bands = {
    "B03": rng.uniform(0.05, 0.75, (height, width)),
    "B04": rng.uniform(0.05, 0.75, (height, width)),
    "B08": rng.uniform(0.05, 0.75, (height, width)),
    "B11": rng.uniform(0.05, 0.75, (height, width))
}

# Create a valid-pixel mask
valid_mask = np.ones((height, width), dtype=bool)

# Run AI prediction
result = predict_land_cover(
    bands,
    valid_mask
)

print("Status:", result["status"])

print("Total pixels:", result["total_pixels"])

print("Valid pixels:", result["valid_pixels"])

print("\nPredicted land-cover categories:")

for category in result["classes"]:

    count = int(
        np.count_nonzero(
            result["predictions"] == category
        )
    )

    percentage = (
        count / result["valid_pixels"]
    ) * 100

    print(
        category,
        ":",
        count,
        "pixels |",
        round(percentage, 2),
        "%"
    )

print(
    "\nAverage prediction confidence:",
    round(
        float(np.mean(result["confidence"][valid_mask])),
        2
    ),
    "%"
)

print("\nAI prediction test completed.")