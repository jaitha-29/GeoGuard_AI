import cv2
import numpy as np


def compare_satellite_images(
    before_image,
    after_image,
    before_valid_mask=None,
    after_valid_mask=None
):

    before_array = np.frombuffer(
        before_image,
        dtype=np.uint8
    )

    after_array = np.frombuffer(
        after_image,
        dtype=np.uint8
    )

    before = cv2.imdecode(
        before_array,
        cv2.IMREAD_COLOR
    )

    after = cv2.imdecode(
        after_array,
        cv2.IMREAD_COLOR
    )

    if before is None or after is None:
        raise ValueError("Unable to read satellite images.")

    after = cv2.resize(
        after,
        (before.shape[1], before.shape[0])
    )

    height, width = before.shape[:2]

    # Use supplied cloud-free masks.
    if before_valid_mask is None:
        before_valid_mask = np.ones(
            (height, width),
            dtype=bool
        )
    else:
        before_valid_mask = np.asarray(
            before_valid_mask,
            dtype=bool
        )

    if after_valid_mask is None:
        after_valid_mask = np.ones(
            (height, width),
            dtype=bool
        )
    else:
        after_valid_mask = np.asarray(
            after_valid_mask,
            dtype=bool
        )

    if before_valid_mask.shape != (height, width):
        raise ValueError(
            "Before image validity mask dimensions do not match."
        )

    if after_valid_mask.shape != (height, width):
        raise ValueError(
            "After image validity mask dimensions do not match."
        )

    # Only pixels clear and valid in BOTH images are compared.
    common_valid_mask = (
        before_valid_mask &
        after_valid_mask
    )

    total_pixels = int(common_valid_mask.size)

    valid_pixels = int(
        np.count_nonzero(common_valid_mask)
    )

    excluded_pixels = total_pixels - valid_pixels

    if valid_pixels == 0:
        raise ValueError(
            "No common cloud-free pixels are available for comparison."
        )

    # Calculate image differences.
    difference = cv2.absdiff(
        before,
        after
    )

    gray_difference = cv2.cvtColor(
        difference,
        cv2.COLOR_BGR2GRAY
    )

    _, change_mask = cv2.threshold(
        gray_difference,
        30,
        255,
        cv2.THRESH_BINARY
    )

    # Remove invalid and cloudy pixels from change detection.
    change_mask[~common_valid_mask] = 0

    kernel = np.ones(
        (3, 3),
        np.uint8
    )

    change_mask = cv2.morphologyEx(
        change_mask,
        cv2.MORPH_OPEN,
        kernel
    )

    # Apply the validity mask again after image processing.
    change_mask[~common_valid_mask] = 0

    changed_pixels = cv2.countNonZero(
        change_mask
    )

    change_percentage = (
        changed_pixels / valid_pixels
    ) * 100

    excluded_percentage = (
        excluded_pixels / total_pixels
    ) * 100

    # Detect changed regions.
    contours, _ = cv2.findContours(
        change_mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    changed_regions = []

    for contour in contours:

        if cv2.contourArea(contour) < 20:
            continue

        epsilon = (
            0.01 *
            cv2.arcLength(contour, True)
        )

        approximation = cv2.approxPolyDP(
            contour,
            epsilon,
            True
        )

        points = []

        for point in approximation:

            x = float(point[0][0])
            y = float(point[0][1])

            points.append([
                round(x / width, 6),
                round(y / height, 6)
            ])

        if len(points) >= 3:
            changed_regions.append(points)

    changed_regions = changed_regions[:100]

    # Highlight only valid changed pixels.
    highlighted_image = after.copy()

    red_overlay = np.zeros_like(after)

    red_overlay[:, :] = (0, 0, 255)

    changed_mask_bool = change_mask > 0

    highlighted_image[changed_mask_bool] = cv2.addWeighted(
        after[changed_mask_bool],
        0.35,
        red_overlay[changed_mask_bool],
        0.65,
        0
    )

    success, encoded_image = cv2.imencode(
        ".png",
        highlighted_image
    )

    if not success:
        raise ValueError(
            "Unable to generate comparison image."
        )

    return {
        "image": encoded_image.tobytes(),
        "changed_pixels": int(changed_pixels),
        "total_pixels": total_pixels,
        "valid_pixels": valid_pixels,
        "excluded_pixels": excluded_pixels,
        "excluded_percentage": round(
            float(excluded_percentage),
            2
        ),
        "change_percentage": round(
            float(change_percentage),
            2
        ),
        "changed_regions": changed_regions,
        "method": (
            "Image differencing with common cloud-free pixel masking"
        )
    }