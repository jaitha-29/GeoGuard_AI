import asyncio

from app.services.land_analysis import analyze_land_changes


async def main():

    print("\nGEOGUARD AI - REAL SATELLITE LAND ANALYSIS")
    print("-------------------------------------------")

    try:

        result = await analyze_land_changes(
            latitude=12.9716,
            longitude=77.5946,
            before_date="2026-10-15",
            after_date="2026-11-15"
        )

        print("\nSTATUS:", result["status"])
        print("MESSAGE:", result["message"])

        print("\nLOCATION")
        print("Latitude:", result["location"]["latitude"])
        print("Longitude:", result["location"]["longitude"])

        print("\nSATELLITE DATES")
        print("Before:", result["before_date"])
        print("After:", result["after_date"])

        classification = result["classification"]

        print("\nLAND CHANGE RESULTS")
        print("Valid pixels:", classification["valid_pixels"])
        print("Invalid pixels:", classification["invalid_pixels"])
        print("Changed pixels:", classification["total_changed_pixels"])
        print(
            "Total change:",
            classification["total_change_percentage"],
            "%"
        )

        print("\nCATEGORY RESULTS")

        for category, details in classification["categories"].items():

            print("\nCategory:", category)
            print("Changed pixels:", details["changed_pixels"])
            print("Percentage:", details["percentage"], "%")

        print("\nREAL SATELLITE LAND ANALYSIS COMPLETED.")

    except Exception as error:

        print("\nLAND ANALYSIS FAILED")
        print("Error:", str(error))


if __name__ == "__main__":
    asyncio.run(main())