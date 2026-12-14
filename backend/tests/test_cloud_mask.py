import sys
import asyncio
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.satellite import (
    get_satellite_image_with_cloud_mask
)


async def main():

    print("\nGEOGUARD AI - CLOUD MASK TEST")
    print("--------------------------------")

    latitude = 12.9716
    longitude = 77.5946
    image_date = "2026-11-15"

    print("Retrieving satellite imagery...")

    result = await get_satellite_image_with_cloud_mask(
        latitude,
        longitude,
        image_date
    )

    print("\nSATELLITE RETRIEVAL RESULTS")
    print("----------------------------")

    print("Image retrieved:", bool(result["image"]))

    print("Total pixels:", result["total_pixels"])

    print("Valid pixels:", result["valid_pixels"])

    print("Excluded pixels:", result["invalid_pixels"])

    print(
        "Excluded pixel percentage:",
        result["cloud_coverage_percentage"],
        "%"
    )

    print("\nMethod:", result["method"])

    print("\nCLOUD MASK TEST COMPLETED.")


if __name__ == "__main__":
    asyncio.run(main())