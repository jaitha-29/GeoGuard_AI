import numpy as np


def calculate_index(numerator, denominator):

    result = np.zeros_like(numerator, dtype=np.float32)

    valid = np.abs(denominator) > 1e-6

    result[valid] = numerator[valid] / denominator[valid]

    return result


def classify_land(before_bands, after_bands, valid_mask=None):

    required_bands = ["B03", "B04", "B08", "B11"]

    for band in required_bands:
        if band not in before_bands or band not in after_bands:
            raise ValueError(f"Missing required band: {band}")

    before = {
        band: np.asarray(before_bands[band], dtype=np.float32)
        for band in required_bands
    }

    after = {
        band: np.asarray(after_bands[band], dtype=np.float32)
        for band in required_bands
    }

    shape = before["B03"].shape

    for band in required_bands:

        if before[band].shape != shape:
            raise ValueError("Before image bands have different dimensions.")

        if after[band].shape != shape:
            raise ValueError("After image bands have different dimensions.")

    if valid_mask is None:
        valid_mask = np.ones(shape, dtype=bool)
    else:
        valid_mask = np.asarray(valid_mask, dtype=bool)

        if valid_mask.shape != shape:
            raise ValueError("Valid mask dimensions do not match satellite images.")

    valid_pixels = int(np.count_nonzero(valid_mask))

    if valid_pixels == 0:
        raise ValueError("No valid satellite pixels available for comparison.")

    # Calculate vegetation index
    before_ndvi = calculate_index(
        before["B08"] - before["B04"],
        before["B08"] + before["B04"]
    )

    after_ndvi = calculate_index(
        after["B08"] - after["B04"],
        after["B08"] + after["B04"]
    )

    # Calculate built-up index
    before_ndbi = calculate_index(
        before["B11"] - before["B08"],
        before["B11"] + before["B08"]
    )

    after_ndbi = calculate_index(
        after["B11"] - after["B08"],
        after["B11"] + after["B08"]
    )

    # Calculate water index
    before_mndwi = calculate_index(
        before["B03"] - before["B11"],
        before["B03"] + before["B11"]
    )

    after_mndwi = calculate_index(
        after["B03"] - after["B11"],
        after["B03"] + after["B11"]
    )

    before_vegetation = before_ndvi > 0.35
    after_vegetation = after_ndvi > 0.35

    before_builtup = (
        (before_ndbi > 0.10) &
        (before_ndvi < 0.25)
    )

    after_builtup = (
        (after_ndbi > 0.10) &
        (after_ndvi < 0.25)
    )

    before_water = before_mndwi > 0.20
    after_water = after_mndwi > 0.20

    # Detect possible land changes
    raw_categories = {
        "new_construction": (
            after_builtup & ~before_builtup & ~after_water
        ),
        "vegetation_growth": (
            after_vegetation & ~before_vegetation
        ),
        "vegetation_removal": (
            before_vegetation & ~after_vegetation
        ),
        "builtup_removal": (
            before_builtup & ~after_builtup
        ),
        "water_increase": (
            after_water & ~before_water
        ),
        "water_decrease": (
            before_water & ~after_water
        )
    }

    # Make categories mutually exclusive
    categories = {}
    assigned = np.zeros(shape, dtype=bool)

    priority = [
        "water_increase",
        "water_decrease",
        "new_construction",
        "builtup_removal",
        "vegetation_growth",
        "vegetation_removal"
    ]

    for category in priority:

        mask = (
            raw_categories[category] &
            valid_mask &
            ~assigned
        )

        categories[category] = mask
        assigned |= mask

    total_pixels = int(np.prod(shape))
    results = {}

    for category, mask in categories.items():

        changed_pixels = int(np.count_nonzero(mask))

        percentage = (
            changed_pixels / valid_pixels
        ) * 100

        results[category] = {
            "changed_pixels": changed_pixels,
            "percentage": round(percentage, 2)
        }

    total_changed_pixels = int(np.count_nonzero(assigned))

    total_change_percentage = (
        total_changed_pixels / valid_pixels
    ) * 100

    return {
        "status": "success",
        "total_pixels": total_pixels,
        "valid_pixels": valid_pixels,
        "invalid_pixels": total_pixels - valid_pixels,
        "total_changed_pixels": total_changed_pixels,
        "total_change_percentage": round(
            total_change_percentage, 2
        ),
        "categories": results,
        "method": "Sentinel-2 spectral index classification with valid-pixel filtering"
    }