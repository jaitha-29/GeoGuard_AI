import numpy as np
from app.services.land_classification import classify_land

height = 100
width = 100

before_bands = {
    "B03": np.full((height, width), 0.2),
    "B04": np.full((height, width), 0.2),
    "B08": np.full((height, width), 0.2),
    "B11": np.full((height, width), 0.2)
}

after_bands = {
    band: values.copy()
    for band, values in before_bands.items()
}

# Simulate vegetation growth
after_bands["B03"][:50, :50] = 0.2
after_bands["B04"][:50, :50] = 0.1
after_bands["B08"][:50, :50] = 0.7
after_bands["B11"][:50, :50] = 0.2

# Simulate possible construction
after_bands["B03"][:30, 50:] = 0.2
after_bands["B04"][:30, 50:] = 0.3
after_bands["B08"][:30, 50:] = 0.2
after_bands["B11"][:30, 50:] = 0.5

result = classify_land(before_bands, after_bands)

print("\nGEO GUARD AI - LAND CLASSIFICATION TEST")
print("----------------------------------------")
print("Status:", result["status"])
print("Total pixels:", result["total_pixels"])
print("Changed pixels:", result["total_changed_pixels"])
print("Total change percentage:", result["total_change_percentage"], "%")

print("\nCATEGORY RESULTS")

for category, details in result["categories"].items():
    print("\nCategory:", category)
    print("Changed pixels:", details["changed_pixels"])
    print("Percentage:", details["percentage"], "%")

print("\nClassification test completed.")