const map = L.map('map').setView([28.6, 77.2], 10);  // Delhi center

let gridLayer = L.layerGroup().addTo(map);
const horizonKeys = ["aqi_now", "aqi_24h", "aqi_48h", "aqi_72h"];
const horizonLabels = ["Now", "+24h", "+48h", "+72h"];

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors'
}).addTo(map);
let gridData = [];
const sourceColors = {
    Industry: "#F57C00",
    Traffic: "#D32F2F",
    Fire: "#8E24AA",
    Urban: "#6D4C41",
    Atmospheric: "#0288D1",
    Weather: "#00ACC1",
    Green: "#43A047"
};

const sourceIcons = {
    Industry: "🏭",
    Traffic: "🚗",
    Fire: "🔥",
    Urban: "🏙",
    Atmospheric: "🌫",
    Weather: "🌦",
    Green: "🌳"
};

async function loadData() {
    const response = await fetch("/api/grid_forecast");
    const payload = await response.json();
    gridData = payload.cells
    stationsUsed = payload.stations_used;
    console.log("Loaded cells:", gridData.length, gridData[0]); 
    renderGrid(0);
}
function updateStats(horizonIndex) {
    const key = horizonKeys[horizonIndex];
    const values = gridData.map(c => c[key]);
    const avg = (values.reduce((a,b) => a+b, 0) / values.length).toFixed(1);
    const min = Math.min(...values).toFixed(1);
    const max = Math.max(...values).toFixed(1);
    document.getElementById("stats").innerText =
        `${horizonLabels[horizonIndex]} — Avg AQI: ${avg} | Min: ${min} | Max: ${max}`;
}

function aqiToColor(aqi, minVal, maxVal) {
    const t = Math.max(0, Math.min(1, (aqi - minVal) / (maxVal - minVal)));
    // simple blue -> green -> yellow -> orange -> red ramp
    if (t < 0.25) return interpolateColor('#2166ac', '#66bd63', t / 0.25);
    if (t < 0.5)  return interpolateColor('#66bd63', '#fee08b', (t - 0.25) / 0.25);
    if (t < 0.75) return interpolateColor('#fee08b', '#f46d43', (t - 0.5) / 0.25);
    return interpolateColor('#f46d43', '#a50026', (t - 0.75) / 0.25);
}

function interpolateColor(c1, c2, factor) {
    const hex = c => [parseInt(c.slice(1,3),16), parseInt(c.slice(3,5),16), parseInt(c.slice(5,7),16)];
    const [r1,g1,b1] = hex(c1), [r2,g2,b2] = hex(c2);
    const r = Math.round(r1 + (r2-r1)*factor);
    const g = Math.round(g1 + (g2-g1)*factor);
    const b = Math.round(b1 + (b2-b1)*factor);
    return `rgb(${r},${g},${b})`;
}
// Uses Leaflet's ImageOverlay with a canvas we draw ourselves
function renderSmoothGrid(horizonIndex) {
    const key = horizonKeys[horizonIndex];
    document.getElementById("horizonLabel").innerText = horizonLabels[horizonIndex];

    const allValues = gridData.map(c => c[key]);
    const minVal = Math.min(...allValues);
    const maxVal = Math.max(...allValues);

    // build a lookup grid indexed by lon/lat
    const lons = [...new Set(gridData.map(c => c.lon))].sort((a,b) => a-b);
    const lats = [...new Set(gridData.map(c => c.lat))].sort((a,b) => a-b);
    const grid = {};
    gridData.forEach(c => grid[`${c.lon}_${c.lat}`] = c[key]);

    const canvas = document.createElement('canvas');
    const scale = 4; // upscale factor for smoother pixels
    canvas.width = lons.length * scale;
    canvas.height = lats.length * scale;
    const ctx = canvas.getContext('2d');

    for (let i = 0; i < lons.length; i++) {
        for (let j = 0; j < lats.length; j++) {
            const val = grid[`${lons[i]}_${lats[j]}`];
            if (val === undefined) continue;
            ctx.fillStyle = aqiToColor(val, minVal, maxVal);
            // flip y-axis since canvas 0,0 is top-left but lat increases upward
            ctx.fillRect(i*scale, (lats.length - 1 - j)*scale, scale, scale);
        }
    }

    if (window.gridOverlay) map.removeLayer(window.gridOverlay);

    const bounds = [[lats[0], lons[0]], [lats[lats.length-1] + 0.01, lons[lons.length-1] + 0.01]];
    window.gridOverlay = L.imageOverlay(canvas.toDataURL(), bounds, { opacity: 0.65 }).addTo(map);

    updateStats(horizonIndex);
}

function renderGrid(horizonIndex) {
    const key = horizonKeys[horizonIndex];
    document.getElementById("horizonLabel").innerText = horizonLabels[horizonIndex];

    const allValues = gridData.map(c => c[key]);
    const minVal = Math.min(...allValues);
    const maxVal = Math.max(...allValues);

    gridLayer.clearLayers();

    const cellSize = 0.01; // matches your 1km grid cell_size
    gridData.forEach(cell => {
        const bounds = [
            [cell.lat, cell.lon],
            [cell.lat + cellSize, cell.lon + cellSize]
        ];
        
        const rect = L.rectangle(bounds, {
        fillColor: aqiToColor(cell[key], minVal, maxVal),
        fillOpacity: 0.5,
        stroke: false
        });

        rect.bindPopup(`AQI (${horizonLabels[horizonIndex]}): ${cell[key].toFixed(1)}`);

        // Click on AQI grid cell
        rect.on("click", function () {

         console.log("GRID CLICKED");

        const lat = cell.lat + cellSize / 2;
        const lon = cell.lon + cellSize / 2;

        loadSourceAttribution(lat, lon);
        });

        rect.addTo(gridLayer);
    });

    updateStats(horizonIndex);
    updateDataPanel(horizonIndex);
}
document.getElementById("slider").addEventListener("input", (e) => {
    renderGrid(parseInt(e.target.value));
});

let stationsUsed = 0;

function updateDataPanel(horizonIndex) {
    const key = horizonKeys[horizonIndex];

    const avg = (arr) => (arr.reduce((a,b) => a+b, 0) / arr.length).toFixed(1);

    document.getElementById("statAqi").innerText = avg(gridData.map(c => c[key]));
    document.getElementById("statWind").innerText = avg(gridData.map(c => c.windspeed)) + " km/h";
    document.getElementById("statWindDir").innerText = avg(gridData.map(c => c.winddirection)) + "°";
    document.getElementById("statTemp").innerText = avg(gridData.map(c => c.temperature)) + "°C";
    document.getElementById("statBLH").innerText = avg(gridData.map(c => c.boundary_layer_height)) + "m";
    document.getElementById("statTraffic").innerText = avg(gridData.map(c => c.congestion_nearby));
    document.getElementById("statFire").innerText = avg(gridData.map(c => c.fire_activity_score));
    document.getElementById("statStations").innerText = stationsUsed;
}

loadData()

let windLayer = L.layerGroup().addTo(map);
let selectedMarker = null;

function windDirectionToRotation(winddir) {
    // winddir is "from" direction; arrow should point where wind is GOING (opposite)
    return (winddir + 180) % 360;
}

async function loadWindData() {
    const response = await fetch("/api/wind_grid");
    const windData = await response.json();
    renderWindArrows(windData);
}

function renderWindArrows(windData) {
    windLayer.clearLayers();

    windData.forEach(station => {
        const rotation = windDirectionToRotation(station.winddirection);
        const size = Math.min(Math.max(station.windspeed * 2, 15), 40); // scale arrow size by speed, clamp

        const arrowIcon = L.divIcon({
            html: `<div style="
                        transform: rotate(${rotation}deg);
                        font-size: ${size}px;
                        color: #1a1a1a;
                        text-shadow: 0 0 2px white, 0 0 2px white;
                    ">↑</div>`,
            className: '',
            iconSize: [size, size],
            iconAnchor: [size/2, size/2]
        });

        L.marker([station.lat, station.lon], { icon: arrowIcon })
            .bindPopup(`Wind: ${station.windspeed} km/h, from ${station.winddirection}°`)
            .addTo(windLayer);
    });
}

document.getElementById("windToggle").addEventListener("change", (e) => {
    if (e.target.checked) {
        loadWindData();
    } else {
        windLayer.clearLayers();
    }
});

async function loadSourceAttribution(lat, lon) {

    // remove previous marker
    if (selectedMarker) {
        map.removeLayer(selectedMarker);
    }

    if (selectedMarker) {
    map.removeLayer(selectedMarker);
    }

    selectedMarker = L.circleMarker([lat, lon], {
    radius: 8,
    color: "#ff0000",
    weight: 3,
    fillColor: "#ffeb3b",
    fillOpacity: 1
    }).addTo(map);

    selectedMarker.bringToFront();
    map.flyTo([lat, lon], 12, {
    duration: 0.8
});

    document.getElementById("loadingText").style.display = "block";
    document.getElementById("loadingText").innerHTML = `
    <div class="spinner"></div>
    <h3>Analyzing Pollution Sources...</h3>`;

    document.getElementById("analysisContent").style.display = "none";

    try {

        const response = await fetch("http://127.0.0.1:5001/predict", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                latitude: lat,
                longitude: lon
            })

        });

        const data = await response.json();

        renderAnalysis(data);

    }

    catch (err) {

        console.error(err);

        document.getElementById("loadingText").innerHTML =
            "Unable to connect to Source Attribution API.";

    }

}

function renderAnalysis(data) {

    document.getElementById("loadingText").style.display = "none";

    document.getElementById("analysisContent").style.display = "block";

    document.getElementById("locationText").innerHTML =

        `<b>Latitude:</b> ${data.location.latitude.toFixed(5)}<br>
         <b>Longitude:</b> ${data.location.longitude.toFixed(5)}`;

    //--------------------------------------------------------

    // Find dominant source

    //--------------------------------------------------------

    let dominant = "";

    let dominantValue = -1;

    Object.entries(data.source_contribution).forEach(([k,v])=>{

        if(v>dominantValue){

            dominant=k;

            dominantValue=v;

        }

    });

    document.getElementById("dominantSource").innerHTML =
    `${sourceIcons[dominant]} ${dominant}`;

    document.getElementById("dominantPercent").innerHTML =
        dominantValue.toFixed(1)+" %";
    document.querySelector(".dominant-card").style.background =
    sourceColors[dominant];

    //--------------------------------------------------------

    // Progress bars

    //--------------------------------------------------------

    let html="";

    Object.entries(data.source_contribution)

        .sort((a,b)=>b[1]-a[1])

        .forEach(([name,val])=>{

            html+=`

            <div class="progress-item">

                <div class="progress-header">

                    <span>${sourceIcons[name]} ${name}</span>

                    <span>${val.toFixed(1)}%</span>

                </div>

                <div class="progress">

                    <div class="progress-fill"
                    style="width:${val}%;
                    background:${sourceColors[name]};">

                    </div>

                </div>

            </div>

            `;

        });

    document.getElementById("progressContainer").innerHTML=html;

    //--------------------------------------------------------

    // Insights

    //--------------------------------------------------------

    html="";

    Object.entries(data.source_contribution)

        .sort((a,b)=>b[1]-a[1])

        .slice(0,3)

        .forEach(([name,val])=>{

            html+=`

            <div class="insight">

            <b>${sourceIcons[name]} ${name}</b> contributes

            <b>${val.toFixed(1)}%</b>

            to pollution at this location.

            </div>

            `;

        });

    document.getElementById("insightsContainer").innerHTML=html;

    //--------------------------------------------------------

    // Actions

    //--------------------------------------------------------

    html="";

    data.recommendations.forEach(r=>{

        html+=`

        <div class="action"
        style="
        border-left:6px solid ${sourceColors[r.source]};
        ">
        <b>${sourceIcons[r.source]} ${r.source}</b>

        <br>

        ${r.recommendation}

        </div>

        `;

    });

    document.getElementById("actionsContainer").innerHTML=html;

}
// ===================================
// Click anywhere on map
// ===================================

map.on("click", function(e){

    console.log("MAP CLICKED");

    console.log(e.latlng);

    const lat = e.latlng.lat;
    const lon = e.latlng.lng;

    loadSourceAttribution(lat, lon);

});
