import base64
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from app.services.satellite import (
    get_copernicus_token,
    get_satellite_image,
    get_satellite_image_with_cloud_mask
)

from app.services.change_detection import (
    compare_satellite_images
)

from app.services.land_analysis import (
    analyze_land_changes
)


router = APIRouter()


# --------------------------------------------------
# 1. TEST COPERNICUS CONNECTION
# --------------------------------------------------

@router.get("/test-connection")
async def test_satellite_connection():

    try:

        token = await get_copernicus_token()

        if token:
            return {
                "status": "success",
                "message": "Copernicus satellite connection successful!"
            }

        raise ValueError("Access token was not received.")

    except Exception as error:

        print("Copernicus connection error:", str(error))

        raise HTTPException(
            status_code=502,
            detail="Copernicus connection failed. Check credentials."
        )


# --------------------------------------------------
# 2. GET ORIGINAL RGB SATELLITE IMAGE
# --------------------------------------------------

@router.get("/image")
async def satellite_image(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    image_date: date = Query(...)
):

    try:

        image_bytes = await get_satellite_image(
            latitude,
            longitude,
            image_date.isoformat()
        )

        return Response(
            content=image_bytes,
            media_type="image/png",
            headers={"Cache-Control": "no-store"}
        )

    except Exception as error:

        print("Satellite image error:", str(error))

        raise HTTPException(
            status_code=502,
            detail=(
                "Satellite image retrieval failed. "
                "Check the date, location and Copernicus data availability."
            )
        )


# --------------------------------------------------
# 3. NATURAL RGB IMAGE AND CLOUD/QUALITY ANALYSIS
# --------------------------------------------------

@router.get("/cloud-analysis")
async def cloud_analysis(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    image_date: date = Query(...)
):

    try:

        # Retrieve original natural RGB image separately
        natural_image = await get_satellite_image(
            latitude,
            longitude,
            image_date.isoformat()
        )

        # Retrieve cloud and quality mask information
        result = await get_satellite_image_with_cloud_mask(
            latitude,
            longitude,
            image_date.isoformat()
        )

        return {
            "status": "success",

            "message": (
                "Natural satellite image and cloud/quality "
                "analysis completed."
            ),

            "image_date_requested": image_date.isoformat(),

            # Original natural RGB image
            "natural_image": base64.b64encode(
                natural_image
            ).decode("utf-8"),

            # Cloud/quality masked image
            "cloud_mask_image": base64.b64encode(
                result["cloud_mask_image"]
            ).decode("utf-8"),

            "total_pixels": result["total_pixels"],

            "valid_pixels": result["valid_pixels"],

            "invalid_pixels": result["invalid_pixels"],

            "cloud_and_quality_percentage": (
                result["cloud_coverage_percentage"]
            ),

            "method": result["method"],

            "note": (
                "Excluded pixels include clouds, cloud shadows, "
                "cirrus, snow, defective pixels and no-data pixels."
            )
        }

    except Exception as error:

        print("Cloud analysis error:", str(error))

        raise HTTPException(
            status_code=502,
            detail=(
                "Satellite cloud analysis failed. "
                "Check satellite data availability and backend logs."
            )
        )


# --------------------------------------------------
# 4. SATELLITE IMAGE COMPARISON
# --------------------------------------------------

@router.get("/compare")
async def compare_images(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    before_date: date = Query(...),
    after_date: date = Query(...)
):

    if before_date >= after_date:

        raise HTTPException(
            status_code=400,
            detail="Before date must be earlier than After date."
        )

    try:

        before_image = await get_satellite_image(
            latitude,
            longitude,
            before_date.isoformat()
        )

        after_image = await get_satellite_image(
            latitude,
            longitude,
            after_date.isoformat()
        )

        result = compare_satellite_images(
            before_image,
            after_image
        )

        return {
            "status": "success",

            "message": "Satellite comparison completed.",

            "before_date": before_date.isoformat(),

            "after_date": after_date.isoformat(),

            "before_image": base64.b64encode(
                before_image
            ).decode("utf-8"),

            "after_image": base64.b64encode(
                after_image
            ).decode("utf-8"),

            "highlighted_image": base64.b64encode(
                result["image"]
            ).decode("utf-8"),

            "changed_pixels": result["changed_pixels"],

            "total_pixels": result["total_pixels"],

            "valid_pixels": result["total_pixels"],

            "change_percentage": result["change_percentage"],

            "changed_regions": result["changed_regions"]
        }

    except Exception as error:

        print("Satellite comparison error:", str(error))

        raise HTTPException(
            status_code=502,
            detail=(
                "Satellite image comparison failed. "
                "Check image availability and backend logs."
            )
        )


# --------------------------------------------------
# 5. MULTISPECTRAL LAND ANALYSIS
# --------------------------------------------------

@router.get("/land-analysis")
async def land_analysis(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    before_date: date = Query(...),
    after_date: date = Query(...)
):

    if before_date >= after_date:

        raise HTTPException(
            status_code=400,
            detail="Before date must be earlier than After date."
        )

    try:

        result = await analyze_land_changes(
            latitude=latitude,
            longitude=longitude,
            before_date=before_date.isoformat(),
            after_date=after_date.isoformat()
        )

        return result

    except ValueError as error:

        print("Land analysis validation error:", str(error))

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:

        print("Land analysis error:", str(error))

        raise HTTPException(
            status_code=502,
            detail=(
                "Multispectral land analysis failed. "
                "Check satellite data availability and backend logs."
            )
        )