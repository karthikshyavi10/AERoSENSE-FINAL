const city = CITY_NAME;
const country = COUNTRY;
const temp = TEMPERATURE;
const aqi = AQI_VALUE;
const lat = LATITUDE;
const lon = LONGITUDE;

function getAQIColor(aqi) {
    if (aqi <= 50) return "#22c55e";
    if (aqi <= 100) return "#eab308";
    if (aqi <= 150) return "#f97316";
    if (aqi <= 200) return "#ef4444";
    if (aqi <= 300) return "#991b1b";
    return "#450a0a";
}

function getAQIStatus(aqi) {
    if (aqi <= 50) return "Good";
    if (aqi <= 100) return "Moderate";
    if (aqi <= 150) return "Sensitive";
    if (aqi <= 200) return "Unhealthy";
    if (aqi <= 300) return "Very Unhealthy";
    return "Hazardous";
}

function popupHTML(city, country, temp, humidity, weather, aqi, status, disease, tips) {
    const color = getAQIColor(aqi);

    let tipsHTML = "";
    if (tips && tips.length > 0) {
        tips.forEach(tip => {
            tipsHTML += `<li>${tip}</li>`;
        });
    }

    return `
        <div>
            <div class="popup-title" style="background:${color};">
                🌍 ${city}, ${country}
            </div>

            <div class="popup-content">
                <p>🌡 Temperature: <b>${temp} °C</b></p>
                <p>💧 Humidity: <b>${humidity || "N/A"}%</b></p>
                <p>☁ Weather: <b>${weather}</b></p>
                <p>🌫 AQI: <b>${aqi}</b></p>
                <p>📊 Status: <b>${status}</b></p>
                <p>🏥 Disease Risk: <b>${disease}</b></p>
                <p>🛡 Precautions:</p>
                <ul>${tipsHTML}</ul>
            </div>
        </div>
    `;
}

const map = L.map("map").setView([lat, lon], 10);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© OpenStreetMap"
}).addTo(map);

const startStatus = getAQIStatus(aqi);

const mainMarker = L.circleMarker([lat, lon], {
    radius: 18,
    color: "#ffffff",
    weight: 4,
    fillColor: getAQIColor(aqi),
    fillOpacity: 1
}).addTo(map);

mainMarker.bindPopup(
    popupHTML(
        city,
        country,
        temp,
        "N/A",
        "Current Weather",
        aqi,
        startStatus,
        "Based on AQI Level",
        []
    )
).openPopup();

L.circle([lat, lon], {
    color: getAQIColor(aqi),
    fillColor: getAQIColor(aqi),
    fillOpacity: 0.2,
    radius: 5000
}).addTo(map);

map.on("click", async function (event) {
    const clickedLat = event.latlng.lat;
    const clickedLon = event.latlng.lng;

    const loadingPopup = L.popup()
        .setLatLng([clickedLat, clickedLon])
        .setContent("Loading weather and AQI data...")
        .openOn(map);

    try {
        const response = await fetch(`/api/location-data?lat=${clickedLat}&lon=${clickedLon}`);
        const data = await response.json();

        if (data.error) {
            loadingPopup.setContent("Unable to fetch data for this place.");
            return;
        }

        const status = data.status;
        const color = getAQIColor(data.aqi);

        const marker = L.circleMarker([clickedLat, clickedLon], {
            radius: 15,
            color: "#ffffff",
            weight: 3,
            fillColor: color,
            fillOpacity: 1
        }).addTo(map);

        marker.bindPopup(
            popupHTML(
                data.city,
                data.country,
                data.temp,
                data.humidity,
                data.weather_status,
                data.aqi,
                status,
                data.disease,
                data.tips
            )
        ).openPopup();

    } catch (error) {
        loadingPopup.setContent("Server error while fetching AQI data.");
    }
});