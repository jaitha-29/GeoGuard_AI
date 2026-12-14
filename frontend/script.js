const API_URL = "http://127.0.0.1:8000";

// --------------------------------------------------
// 1. INITIALIZE MAP
// --------------------------------------------------

const map = L.map("map").setView([20.5937, 78.9629], 5);

const streetLayer = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19
    }
);

const satelliteLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
        attribution: "Tiles &copy; Esri",
        maxZoom: 19
    }
);

streetLayer.addTo(map);

L.control.layers({
    "Street Map": streetLayer,
    "Satellite View": satelliteLayer
}).addTo(map);


// --------------------------------------------------
// 2. LOCATION AND IMAGE VARIABLES
// --------------------------------------------------

let locationMarker = null;

let lastLatitude = null;
let lastLongitude = null;

let beforeImageURL = null;
let afterImageURL = null;

let changedRegionsLayer = L.layerGroup().addTo(map);


// --------------------------------------------------
// 3. SEARCH LOCATION
// --------------------------------------------------

async function searchLocation() {

    const place = document
        .getElementById("placeInput")
        .value.trim();

    const result = document.getElementById("result");

    if (!place) {
        result.textContent = "Please enter a location.";
        return;
    }

    result.textContent = "Searching location...";

    try {

        const response = await fetch(
            `${API_URL}/api/location/search?place=${encodeURIComponent(place)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Location search failed."
            );
        }

        lastLatitude = data.latitude;
        lastLongitude = data.longitude;

        if (
            typeof lastLatitude !== "number" ||
            typeof lastLongitude !== "number"
        ) {
            throw new Error(
                "Location coordinates were not returned."
            );
        }

        if (locationMarker) {
            map.removeLayer(locationMarker);
        }

        changedRegionsLayer.clearLayers();

        locationMarker = L.marker([
            lastLatitude,
            lastLongitude
        ])
            .addTo(map)
            .bindPopup(`<b>${place}</b>`)
            .openPopup();

        map.setView([
            lastLatitude,
            lastLongitude
        ], 14);

        result.textContent =
            `Location found successfully! Latitude: ${lastLatitude}, Longitude: ${lastLongitude}`;

        document.getElementById("comparisonResult").textContent =
            "Location selected. Choose two dates to compare.";

    } catch (error) {

        console.error(error);

        result.textContent =
            error.message || "Unable to find location.";
    }
}


// --------------------------------------------------
// 4. FETCH CLOUD ANALYSIS FOR ONE DATE
// --------------------------------------------------

async function fetchCloudAnalysis(imageDate) {

    const apiURL =
        `${API_URL}/api/satellite/cloud-analysis` +
        `?latitude=${lastLatitude}` +
        `&longitude=${lastLongitude}` +
        `&image_date=${encodeURIComponent(imageDate)}`;

    const response = await fetch(apiURL);

    const data = await response.json();

    if (!response.ok) {

        const detail = data.detail;

        throw new Error(
            typeof detail === "string"
                ? detail
                : detail?.message || "Cloud analysis failed."
        );
    }

    if (
        data.status !== "success" ||
        !data.natural_image ||
        !data.cloud_mask_image
    ) {
        throw new Error(
            "Invalid cloud analysis response."
        );
    }

    return data;
}


// --------------------------------------------------
// 5. READ VALID PIXELS FROM TRANSPARENT CLOUD MASK
// --------------------------------------------------

async function getCloudMaskData(base64Image) {

    return new Promise((resolve, reject) => {

        const image = new Image();

        image.onload = function () {

            try {

                const canvas = document.createElement("canvas");

                canvas.width = image.naturalWidth;
                canvas.height = image.naturalHeight;

                const context = canvas.getContext("2d", {
                    willReadFrequently: true
                });

                context.drawImage(
                    image,
                    0,
                    0
                );

                const imageData = context.getImageData(
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                const pixels = imageData.data;

                const validMask = new Uint8Array(
                    canvas.width * canvas.height
                );

                let validPixels = 0;

                for (
                    let i = 0, pixelIndex = 0;
                    i < pixels.length;
                    i += 4, pixelIndex++
                ) {

                    // Alpha greater than zero means valid.
                    if (pixels[i + 3] > 0) {

                        validMask[pixelIndex] = 1;

                        validPixels++;
                    }
                }

                resolve({
                    width: canvas.width,
                    height: canvas.height,
                    totalPixels: canvas.width * canvas.height,
                    validPixels,
                    validMask
                });

            } catch (error) {

                reject(
                    new Error(
                        "Unable to read cloud mask pixels: " + error.message
                    )
                );
            }
        };

        image.onerror = function () {

            reject(
                new Error("Unable to load cloud mask image.")
            );
        };

        image.src = `data:image/png;base64,${base64Image}`;
    });
}


// --------------------------------------------------
// 6. CALCULATE COMMON VALID PIXELS
// --------------------------------------------------

function calculateCommonValidCoverage(
    beforeMask,
    afterMask
) {

    if (
        beforeMask.width !== afterMask.width ||
        beforeMask.height !== afterMask.height
    ) {

        throw new Error(
            "Before and after cloud masks have different dimensions."
        );
    }

    let commonValidPixels = 0;

    const totalPixels = beforeMask.totalPixels;

    for (let i = 0; i < totalPixels; i++) {

        if (
            beforeMask.validMask[i] === 1 &&
            afterMask.validMask[i] === 1
        ) {

            commonValidPixels++;
        }
    }

    const commonValidPercentage =
        totalPixels > 0
            ? (commonValidPixels / totalPixels) * 100
            : 0;

    return {
        commonValidPixels,
        totalPixels,
        commonValidPercentage: Number(
            commonValidPercentage.toFixed(2)
        )
    };
}


// --------------------------------------------------
// 7. COMPARE SATELLITE IMAGES
// --------------------------------------------------

async function compareSatelliteImages() {

    const beforeDate =
        document.getElementById("beforeDate").value;

    const afterDate =
        document.getElementById("afterDate").value;

    const comparisonResult =
        document.getElementById("comparisonResult");

    const beforeStatus =
        document.getElementById("beforeStatus");

    const afterStatus =
        document.getElementById("afterStatus");

    const detectionStatus =
        document.getElementById("detectionStatus");

    const button =
        document.querySelector(
            "#comparison .compare-button"
        );

    resetCloudAnalysisDisplay();

    if (lastLatitude === null || lastLongitude === null) {

        comparisonResult.textContent =
            "Please search for a location first.";

        return;
    }

    if (!beforeDate || !afterDate) {

        comparisonResult.textContent =
            "Please select both image dates.";

        return;
    }

    if (beforeDate >= afterDate) {

        comparisonResult.textContent =
            "Before date must be earlier than After date.";

        return;
    }

    comparisonResult.textContent =
        "Retrieving natural satellite images and analyzing cloud coverage. Please wait...";

    beforeStatus.textContent =
        "Retrieving older satellite image...";

    afterStatus.textContent =
        "Retrieving recent satellite image...";

    detectionStatus.textContent =
        "Comparing satellite images...";

    button.disabled = true;

    changedRegionsLayer.clearLayers();

    try {

        // RGB comparison request
        const comparisonURL =
            `${API_URL}/api/satellite/compare` +
            `?latitude=${lastLatitude}` +
            `&longitude=${lastLongitude}` +
            `&before_date=${encodeURIComponent(beforeDate)}` +
            `&after_date=${encodeURIComponent(afterDate)}`;

        // Fetch comparison and both cloud analyses together
        const [
            comparisonResponse,
            beforeCloudData,
            afterCloudData
        ] = await Promise.all([

            fetch(comparisonURL).then(async response => {

                const data = await response.json();

                if (!response.ok) {

                    const detail = data.detail;

                    throw new Error(
                        typeof detail === "string"
                            ? detail
                            : detail?.message || "Satellite comparison failed."
                    );
                }

                return data;
            }),

            fetchCloudAnalysis(beforeDate),

            fetchCloudAnalysis(afterDate)
        ]);

        const data = comparisonResponse;

        // --------------------------------------------------
        // NATURAL BEFORE AND AFTER IMAGES
        // --------------------------------------------------

        if (beforeImageURL) {
            URL.revokeObjectURL(beforeImageURL);
        }

        beforeImageURL = URL.createObjectURL(
            base64ToBlob(beforeCloudData.natural_image)
        );

        document.getElementById("beforeImage").src =
            beforeImageURL;

        beforeStatus.textContent =
            `Natural before image requested: ${beforeDate}`;

        if (afterImageURL) {
            URL.revokeObjectURL(afterImageURL);
        }

        afterImageURL = URL.createObjectURL(
            base64ToBlob(afterCloudData.natural_image)
        );

        document.getElementById("afterImage").src =
            afterImageURL;

        afterStatus.textContent =
            `Natural after image requested: ${afterDate}`;


        // --------------------------------------------------
        // HIGHLIGHTED CHANGE IMAGE
        // --------------------------------------------------

        document.getElementById("highlightedImage").src =
            `data:image/png;base64,${data.highlighted_image}`;


        // --------------------------------------------------
        // CHANGE DETECTION STATISTICS
        // --------------------------------------------------

        document.getElementById("changedPixels").textContent =
            Number(data.changed_pixels).toLocaleString();

        document.getElementById("totalPixels").textContent =
            Number(data.total_pixels).toLocaleString();

        document.getElementById("changePercentage").textContent =
            `${data.change_percentage}%`;


        // --------------------------------------------------
        // CLOUD MASK ANALYSIS
        // --------------------------------------------------

        const beforeMask = await getCloudMaskData(
            beforeCloudData.cloud_mask_image
        );

        const afterMask = await getCloudMaskData(
            afterCloudData.cloud_mask_image
        );

        const commonCoverage = calculateCommonValidCoverage(
            beforeMask,
            afterMask
        );

        displayCloudAnalysis(
            beforeCloudData,
            afterCloudData,
            commonCoverage
        );


        // --------------------------------------------------
        // DRAW CHANGED REGIONS ON MAP
        // --------------------------------------------------

        displayChangedRegions(
            data.changed_regions || []
        );

        detectionStatus.textContent =
            "Changed regions highlighted in red on the image and map. Cloud quality was analyzed separately.";

        comparisonResult.textContent =
            "Natural satellite images retrieved. Cloud analysis and satellite comparison completed successfully.";

        console.log(
            "GeoGuard AI comparison results:",
            {
                comparison: data,
                beforeCloudAnalysis: beforeCloudData,
                afterCloudAnalysis: afterCloudData,
                commonCoverage
            }
        );

    } catch (error) {

        console.error(
            "Satellite comparison error:",
            error
        );

        comparisonResult.textContent =
            error.message || "Unable to compare satellite images.";

        detectionStatus.textContent =
            "Comparison could not be completed.";

        const cloudStatus =
            document.getElementById("cloudAnalysisStatus");

        if (cloudStatus) {
            cloudStatus.textContent = error.message;
        }

    } finally {

        button.disabled = false;
    }
}


// --------------------------------------------------
// 8. DISPLAY CLOUD ANALYSIS
// --------------------------------------------------

function displayCloudAnalysis(
    beforeData,
    afterData,
    commonCoverage
) {

    const beforeCloud =
        document.getElementById("beforeCloudCoverage");

    const afterCloud =
        document.getElementById("afterCloudCoverage");

    const commonCoverageElement =
        document.getElementById("commonValidCoverage");

    const validPixels =
        document.getElementById("cloudValidPixels");

    const status =
        document.getElementById("cloudAnalysisStatus");

    if (
        !beforeCloud ||
        !afterCloud ||
        !commonCoverageElement ||
        !validPixels ||
        !status
    ) {

        console.warn(
            "Cloud analysis HTML elements were not found."
        );

        return;
    }

    const beforeExcluded =
        Number(beforeData.cloud_and_quality_percentage);

    const afterExcluded =
        Number(afterData.cloud_and_quality_percentage);

    beforeCloud.textContent =
        `${beforeExcluded.toFixed(2)}%`;

    afterCloud.textContent =
        `${afterExcluded.toFixed(2)}%`;

    commonCoverageElement.textContent =
        `${commonCoverage.commonValidPercentage}%`;

    validPixels.textContent =
        Number(
            commonCoverage.commonValidPixels
        ).toLocaleString();

    status.textContent =
        `Before excluded pixels: ${beforeExcluded.toFixed(2)}%. After excluded pixels: ${afterExcluded.toFixed(2)}%. Common valid coverage: ${commonCoverage.commonValidPercentage}%. Cloud masks were analyzed separately; current RGB change detection is not yet cloud-filtered.`;
}


// --------------------------------------------------
// 9. RESET CLOUD ANALYSIS DISPLAY
// --------------------------------------------------

function resetCloudAnalysisDisplay() {

    const elements = {

        beforeCloudCoverage: "0%",

        afterCloudCoverage: "0%",

        commonValidCoverage: "0%",

        cloudValidPixels: "0",

        cloudAnalysisStatus:
            "Cloud and image-quality information will appear after satellite comparison."
    };

    for (const [id, value] of Object.entries(elements)) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }
}


// --------------------------------------------------
// 10. MULTISPECTRAL LAND CLASSIFICATION
// --------------------------------------------------

async function analyzeLandClassification() {

    const status =
        document.getElementById("landAnalysisStatus");

    const button =
        document.getElementById("landAnalysisButton");

    const beforeDate =
        document.getElementById("beforeDate").value;

    const afterDate =
        document.getElementById("afterDate").value;

    if (lastLatitude === null || lastLongitude === null) {

        status.textContent =
            "Please search for a location first.";

        return;
    }

    if (!beforeDate || !afterDate) {

        status.textContent =
            "Please select both satellite dates above.";

        return;
    }

    if (beforeDate >= afterDate) {

        status.textContent =
            "Before date must be earlier than After date.";

        return;
    }

    status.textContent =
        "Retrieving multispectral satellite data. Please wait...";

    button.disabled = true;

    try {

        const apiURL =
            `${API_URL}/api/satellite/land-analysis` +
            `?latitude=${lastLatitude}` +
            `&longitude=${lastLongitude}` +
            `&before_date=${encodeURIComponent(beforeDate)}` +
            `&after_date=${encodeURIComponent(afterDate)}`;

        const response = await fetch(apiURL);

        const data = await response.json();

        if (!response.ok) {

            const detail = data.detail;

            throw new Error(
                typeof detail === "string"
                    ? detail
                    : detail?.message || "Land classification failed."
            );
        }

        if (
            data.status !== "success" ||
            !data.classification
        ) {

            throw new Error(
                "Invalid land classification response."
            );
        }

        const classification = data.classification;

        // Overall statistics
        document.getElementById("validPixels").textContent =
            Number(classification.valid_pixels).toLocaleString();

        document.getElementById("invalidPixels").textContent =
            Number(classification.invalid_pixels).toLocaleString();

        document.getElementById("classifiedChangedPixels").textContent =
            Number(classification.total_changed_pixels).toLocaleString();

        document.getElementById("classifiedChangePercentage").textContent =
            `${classification.total_change_percentage}%`;

        // Category configuration
        const categoryElements = {

            new_construction: {
                pixels: "newConstructionPixels",
                percentage: "newConstructionPercentage"
            },

            vegetation_growth: {
                pixels: "vegetationGrowthPixels",
                percentage: "vegetationGrowthPercentage"
            },

            vegetation_removal: {
                pixels: "vegetationRemovalPixels",
                percentage: "vegetationRemovalPercentage"
            },

            builtup_removal: {
                pixels: "builtupRemovalPixels",
                percentage: "builtupRemovalPercentage"
            },

            water_increase: {
                pixels: "waterIncreasePixels",
                percentage: "waterIncreasePercentage"
            },

            water_decrease: {
                pixels: "waterDecreasePixels",
                percentage: "waterDecreasePercentage"
            }
        };

        for (const [category, elements] of Object.entries(categoryElements)) {

            const details = classification.categories[category];

            if (!details) {
                throw new Error(
                    `Missing classification category: ${category}`
                );
            }

            document.getElementById(elements.pixels).textContent =
                `${Number(details.changed_pixels).toLocaleString()} pixels`;

            document.getElementById(elements.percentage).textContent =
                `${details.percentage}%`;
        }

        status.textContent =
            "Multispectral land analysis completed successfully!";

        console.log(
            "GeoGuard AI multispectral results:",
            data
        );

    } catch (error) {

        console.error("Land classification error:", error);

        status.textContent =
            error.message || "Unable to complete land classification.";

    } finally {

        button.disabled = false;
    }
}