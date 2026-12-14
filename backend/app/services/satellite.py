import httpx
import cv2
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


# Get Copernicus access token
async def get_copernicus_token():

    if not check_copernicus_credentials():
        raise ValueError("Copernicus credentials are missing.")

    payload = {
        "grant_type": "client_credentials",
        "client_id": COPERNICUS_CLIENT_ID,
        "client_secret": COPERNICUS_CLIENT_SECRET
    }

    async with httpx.AsyncClient(timeout=30.0) as client:

        response = await client.post(
            TOKEN_URL,
            data=payload
        )

        response.raise_for_status()

        return response.json()["access_token"]


# Existing natural RGB satellite image retrieval
async def get_satellite_image(
    latitude,
    longitude,
    image_date
):

    token = await get_copernicus_token()

    selected_date = date.fromisoformat(image_date)

    start_date = selected_date - timedelta(days=15)
    end_date = selected_date + timedelta(days=15)

    offset = 0.01

    bbox = [
        longitude - offset,
        latitude - offset,
        longitude + offset,
        latitude + offset
    ]

    evalscript = """
    //VERSION=3

    function setup() {
        return {
            input: ["B02", "B03", "B04", "dataMask"],
            output: {
                bands: 4,
                sampleType: "AUTO"
            }
        };
    }

    function evaluatePixel(sample) {

        if (sample.dataMask === 0) {
            return [0, 0, 0, 0];
        }

        return [
            2.5 * sample.B04,
            2.5 * sample.B03,
            2.5 * sample.B02,
            1
        ];
    }
    """

    payload = {
        "input": {
            "bounds": {
                "bbox": bbox,
                "properties": {
                    "crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"
                }
            },
            "data": [{
                "type": "sentinel-2-l2a",
                "dataFilter": {
                    "timeRange": {
                        "from": f"{start_date}T00:00:00Z",
                        "to": f"{end_date}T23:59:59Z"
                    },
                    "mosaickingOrder": "leastCC",
                    "maxCloudCoverage": 80
                }
            }]
        },
        "output": {
            "width": 512,
            "height": 512,
            "responses": [{
                "identifier": "default",
                "format": {
                    "type": "image/png"
                }
            }]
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
            json=payload,
            headers=headers
        )

        response.raise_for_status()

        return response.content


# Retrieve RGB imagery and cloud/quality mask
async def get_satellite_image_with_cloud_mask(
    latitude,
    longitude,
    image_date
):

    token = await get_copernicus_token()

    selected_date = date.fromisoformat(image_date)

    start_date = selected_date - timedelta(days=15)
    end_date = selected_date + timedelta(days=15)

    offset = 0.01

    bbox = [
        longitude - offset,
        latitude - offset,
        longitude + offset,
        latitude + offset
    ]

    evalscript = """
    //VERSION=3

    function setup() {

        return {
            input: [
                "B02",
                "B03",
                "B04",
                "SCL",
                "dataMask"
            ],
            output: {
                bands: 5,
                sampleType: "FLOAT32"
            }
        };
    }

    function evaluatePixel(sample) {

        return [
            sample.B02,
            sample.B03,
            sample.B04,
            sample.SCL,
            sample.dataMask
        ];
    }
    """

    payload = {
        "input": {
            "bounds": {
                "bbox": bbox,
                "properties": {
                    "crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"
                }
            },
            "data": [{
                "type": "sentinel-2-l2a",
                "dataFilter": {
                    "timeRange": {
                        "from": f"{start_date}T00:00:00Z",
                        "to": f"{end_date}T23:59:59Z"
                    },
                    "mosaickingOrder": "leastCC",
                    "maxCloudCoverage": 80
                }
            }]
        },
        "output": {
            "width": 512,
            "height": 512,
            "responses": [{
                "identifier": "default",
                "format": {
                    "type": "image/tiff"
                }
            }]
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
            json=payload,
            headers=headers
        )

        response.raise_for_status()

    # Read returned TIFF
    with MemoryFile(response.content) as memory_file:

        with memory_file.open() as dataset:

            if dataset.count != 5:
                raise ValueError(
                    f"Expected 5 raster bands, received {dataset.count}."
                )

            blue = dataset.read(1)
            green = dataset.read(2)
            red = dataset.read(3)

            scl = dataset.read(4).astype(np.uint8)

            data_mask = dataset.read(5) > 0

    # Exclude invalid, cloud, shadow, cirrus and snow pixels
    invalid_scl_classes = [
        0, 1, 3, 8, 9, 10, 11
    ]

    excluded_mask = np.isin(
        scl,
        invalid_scl_classes
    )

    valid_mask = (
        data_mask &
        ~excluded_mask
    )

    total_pixels = int(valid_mask.size)

    valid_pixels = int(
        np.count_nonzero(valid_mask)
    )

    invalid_pixels = total_pixels - valid_pixels

    excluded_percentage = (
        invalid_pixels / total_pixels
    ) * 100 if total_pixels else 0

    # Construct natural RGB image
    rgb = np.stack(
        [red, green, blue],
        axis=-1
    )

    rgb = np.clip(
        rgb * 2.5 * 255,
        0,
        255
    ).astype(np.uint8)

    # Convert RGB to OpenCV BGR
    bgr = cv2.cvtColor(
        rgb,
        cv2.COLOR_RGB2BGR
    )

    # Transparent pixels are excluded from analysis
    alpha = (
        valid_mask.astype(np.uint8) * 255
    )

    bgra = np.dstack([
        bgr,
        alpha
    ])

    success, encoded_image = cv2.imencode(
        ".png",
        bgra
    )

    if not success:
        raise ValueError(
            "Unable to generate cloud-masked satellite image."
        )

    cloud_mask_image = encoded_image.tobytes()

    return {
        # Original key
        "image": cloud_mask_image,

        # Compatibility key used by cloud-analysis routes
        "cloud_mask_image": cloud_mask_image,

        "valid_mask": valid_mask,
        "excluded_mask": excluded_mask,
        "scl": scl,

        "total_pixels": total_pixels,
        "valid_pixels": valid_pixels,
        "invalid_pixels": invalid_pixels,

        "cloud_coverage_percentage": round(
            float(excluded_percentage),
            2
        ),

        "excluded_percentage": round(
            float(excluded_percentage),
            2
        ),

        "method": (
            "Sentinel-2 RGB imagery with SCL and dataMask filtering"
        )
    }