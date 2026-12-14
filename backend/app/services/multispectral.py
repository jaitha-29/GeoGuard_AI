import httpx
import numpy as np

from datetime import date, timedelta
from rasterio.io import MemoryFile

from app.config import (
    COPERNICUS_CLIENT_ID,
    COPERNICUS_CLIENT_SECRET,
    check_copernicus_credentials
)


TOKEN_URL = (
    "https://identity.dataspace.copernicus.eu/"
    "auth/realms/CDSE/protocol/openid-connect/token"
)

PROCESS_URL = "https://sh.dataspace.copernicus.eu/process/v1"


async def get_multispectral_bands(
    latitude,
    longitude,
    image_date
):

    if not check_copernicus_credentials():
        raise ValueError("Copernicus credentials are missing.")

    # Get Copernicus access token
    payload = {
        "grant_type": "client_credentials",
        "client_id": COPERNICUS_CLIENT_ID,
        "client_secret": COPERNICUS_CLIENT_SECRET
    }

    async with httpx.AsyncClient(timeout=30.0) as client:

        token_response = await client.post(
            TOKEN_URL,
            data=payload
        )

        token_response.raise_for_status()

        token = token_response.json()["access_token"]

    # Satellite image date range
    selected_date = date.fromisoformat(image_date)

    start_date = selected_date - timedelta(days=15)
    end_date = selected_date + timedelta(days=15)

    # Create bounding box
    offset = 0.01

    bbox = [
        longitude - offset,
        latitude - offset,
        longitude + offset,
        latitude + offset
    ]

    # Retrieve spectral bands and SCL
    evalscript = """
    //VERSION=3

    function setup() {
        return {
            input: [
                "B03",
                "B04",
                "B08",
                "B11",
                "SCL",
                "dataMask"
            ],
            output: {
                bands: 6,
                sampleType: "FLOAT32"
            }
        };
    }

    function evaluatePixel(sample) {

        return [
            sample.B03,
            sample.B04,
            sample.B08,
            sample.B11,
            sample.dataMask,
            sample.SCL
        ];
    }
    """

    request_payload = {
        "input": {
            "bounds": {
                "bbox": bbox,
                "properties": {
                    "crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"
                }
            },
            "data": [
                {
                    "type": "sentinel-2-l2a",
                    "dataFilter": {
                        "timeRange": {
                            "from": f"{start_date}T00:00:00Z",
                            "to": f"{end_date}T23:59:59Z"
                        },
                        "mosaickingOrder": "leastCC",
                        "maxCloudCoverage": 80
                    }
                }
            ]
        },
        "output": {
            "width": 512,
            "height": 512,
            "responses": [
                {
                    "identifier": "default",
                    "format": {
                        "type": "image/tiff"
                    }
                }
            ]
        },
        "evalscript": evalscript
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=120.0) as client:

        response = await client.post(
            PROCESS_URL,
            json=request_payload,
            headers=headers
        )

        response.raise_for_status()

    # Read multispectral GeoTIFF
    with MemoryFile(response.content) as memory_file:

        with memory_file.open() as dataset:

            if dataset.count != 6:
                raise ValueError(
                    f"Expected 6 raster bands, received {dataset.count}."
                )

            bands = {
                "B03": dataset.read(1),
                "B04": dataset.read(2),
                "B08": dataset.read(3),
                "B11": dataset.read(4)
            }

            data_mask = dataset.read(5) > 0
            scl = dataset.read(6).astype(np.uint8)

            # Exclude no-data, defective, shadow, cloud and snow pixels
            invalid_scl = np.isin(
                scl,
                [0, 1, 3, 8, 9, 10, 11]
            )

            valid_mask = data_mask & ~invalid_scl

            raster_crs = (
                dataset.crs.to_string()
                if dataset.crs else None
            )

            raster_transform = list(dataset.transform)

    return {
        "bands": bands,
        "valid_mask": valid_mask,
        "scl": scl,
        "valid_pixels": int(np.count_nonzero(valid_mask)),
        "total_pixels": int(valid_mask.size),
        "width": 512,
        "height": 512,
        "crs": raster_crs,
        "transform": raster_transform,
        "requested_date": image_date,
        "method": "Sentinel-2 L2A multispectral retrieval with SCL cloud filtering"
    }