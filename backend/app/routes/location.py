from fastapi import APIRouter, HTTPException
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderServiceError

router = APIRouter()

geolocator = Nominatim(
    user_agent="GeoGuard_AI_Land_Monitoring"
)


@router.get("/search")
def search_location(place: str):

    if not place.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid location."
        )

    try:
        location = geolocator.geocode(
            place,
            timeout=10
        )

        if location is None:
            raise HTTPException(
                status_code=404,
                detail="Location not found."
            )

        return {
            "message": "Location found successfully!",
            "place": location.address,
            "latitude": location.latitude,
            "longitude": location.longitude
        }

    except GeocoderServiceError:
        raise HTTPException(
            status_code=503,
            detail="Location service is temporarily unavailable."
        )