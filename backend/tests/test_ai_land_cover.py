import sys
import asyncio
from pathlib import Path

# Add backend folder to Python import path
BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.multispectral import get_multispectral_bands
from app.services.ai_land_cover import analyze_satellite_land_cover


async def main():

    print("\nGEO GUARD AI - REAL SATELLITE AI TEST")
    print("--------------------------------------")

    latitude = 12.9716
    longitude = 77.5946
    image_date = "2026-11-15"

    print("Retrieving Sentinel-2 satellite data...")

    satellite_result = await get_multispectral_bands(
        latitude,
        longitude,
        image_date
    )

    print("Satellite data retrieved successfully.")

    print("Running AI land-cover classification...")

    result = analyze_satellite_land_cover(
        bands=satellite_result["bands"],
        valid_mask=satellite_result["valid_mask"]
    )

    print("\nAI CLASSIFICATION RESULTS")
    print("-------------------------")

    print("Status:", result["status"])
    print("Total pixels:", result["total_pixels"])
    print("Valid pixels:", result["valid_pixels"])
    print("Invalid pixels:", result["invalid_pixels"])

    print(
        "Average confidence:",
        result["average_confidence"],
        "%"
    )

    print("\nLand-cover categories:")

    for category, values in result["categories"].items():

        print(
            category,
            ":",
            values["pixels"],
            "pixels |",
            values["percentage"],
            "%"
        )

    print("\nWarning:", result["warning"])

    print("\nREAL SATELLITE AI TEST COMPLETED.")


if __name__ == "__main__":
    asyncio.run(main())