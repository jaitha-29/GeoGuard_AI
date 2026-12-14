import asyncio
import numpy as np

from app.services.multispectral import get_multispectral_bands


async def main():

    print("\nGEOGUARD AI - MULTISPECTRAL TEST")
    print("--------------------------------")

    try:

        result = await get_multispectral_bands(
            latitude=12.9716,
            longitude=77.5946,
            image_date="2026-11-15"
        )

        print("Status: SUCCESS")

        print("Requested date:", result["requested_date"])

        print("Satellite method:", result["method"])

        print("\nSPECTRAL BAND RESULTS")

        for band, values in result["bands"].items():

            print("\nBand:", band)
            print("Shape:", values.shape)
            print("Minimum:", float(np.min(values)))
            print("Maximum:", float(np.max(values)))

            if not np.all(np.isfinite(values)):
                print("Warning: Non-finite values detected.")

        print("\nCLOUD FILTER RESULTS")

        print("Total pixels:", result["total_pixels"])
        print("Valid pixels:", result["valid_pixels"])

        valid_percentage = (
            result["valid_pixels"] /
            result["total_pixels"]
        ) * 100

        print("Valid pixel percentage:", round(valid_percentage, 2), "%")

        print("Coordinate system:", result["crs"])

        print("\nMultispectral test completed.")

    except Exception as error:

        print("\nMULTISPECTRAL TEST FAILED")
        print("Error:", str(error))


if __name__ == "__main__":
    asyncio.run(main())