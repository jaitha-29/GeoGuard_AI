import asyncio

from app.services.multispectral import get_multispectral_bands

from app.services.land_classification import classify_land


async def analyze_land_changes(
    latitude,
    longitude,
    before_date,
    after_date
):

    # Retrieve both satellite images
    before_result, after_result = await asyncio.gather(

        get_multispectral_bands(
            latitude,
            longitude,
            before_date
        ),

        get_multispectral_bands(
            latitude,
            longitude,
            after_date
        )
    )

    # Retrieve spectral bands
    before_bands = before_result["bands"]
    after_bands = after_result["bands"]

    # Both images must have matching dimensions
    if before_bands["B03"].shape != after_bands["B03"].shape:
        raise ValueError("Before and after image dimensions do not match.")

    # Only compare pixels valid in both images
    valid_mask = (
        before_result["valid_mask"] &
        after_result["valid_mask"]
    )

    # Run land classification
    classification = classify_land(
        before_bands,
        after_bands,
        valid_mask
    )

    return {
        "status": "success",
        "message": "Multispectral land analysis completed.",
        "location": {
            "latitude": latitude,
            "longitude": longitude
        },
        "before_date": before_date,
        "after_date": after_date,
        "classification": classification,
        "before_requested_date": before_result["requested_date"],
        "after_requested_date": after_result["requested_date"],
        "method": "Sentinel-2 multispectral comparison"
    }