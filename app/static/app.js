const countrySelect = document.getElementById("country-select");
const statusElement = document.getElementById("status");
const errorElement = document.getElementById("error");

const map = L.map("map", {
  zoomControl: true,
});

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
}).addTo(map);

map.setView([49.8153, 6.1296], 8);

let buildingsLayer = null;
let activeRequestId = 0;

function setStatus(message) {
  statusElement.textContent = message || "";
}

function setError(message) {
  errorElement.textContent = message || "";
  errorElement.classList.toggle("visible", Boolean(message));
}

function clearBuildingsLayer() {
  if (buildingsLayer) {
    map.removeLayer(buildingsLayer);
    buildingsLayer = null;
  }
}

function createBuildingsLayer(geojson) {
  return L.geoJSON(geojson, {
    style: () => ({
      color: "#5d7488",
      weight: 1,
      fillColor: "#7d95aa",
      fillOpacity: 0.45,
    }),
    onEachFeature: (_, layer) => {
      layer.on({
        mouseover: () => {
          layer.setStyle({
            weight: 2,
            fillOpacity: 0.6,
          });
        },
        mouseout: () => {
          layer.setStyle({
            weight: 1,
            fillOpacity: 0.45,
          });
        },
      });
    },
  });
}

async function fetchJson(url) {
  const response = await fetch(url);
  const payload = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = payload.detail || "Не удалось загрузить данные.";
    throw new Error(detail);
  }

  return payload;
}

async function loadCountries() {
  const countries = await fetchJson("/api/countries");
  countrySelect.innerHTML = "";

  countries.forEach((country) => {
    const option = document.createElement("option");
    option.value = country.code;
    option.textContent = country.name;
    countrySelect.appendChild(option);
  });

  if (countries.some((country) => country.code === "luxembourg")) {
    countrySelect.value = "luxembourg";
  }
}

async function loadBuildings(countryCode) {
  const requestId = ++activeRequestId;

  clearBuildingsLayer();
  setError("");
  setStatus("Загрузка данных...");

  try {
    const geojson = await fetchJson(`/api/buildings?country=${encodeURIComponent(countryCode)}`);

    if (requestId !== activeRequestId) {
      return;
    }

    buildingsLayer = createBuildingsLayer(geojson).addTo(map);

    const bounds = buildingsLayer.getBounds();
    if (bounds.isValid()) {
      map.fitBounds(bounds.pad(0.05));
    }

    setStatus(`Загружено объектов: ${geojson.features.length}`);
  } catch (error) {
    if (requestId !== activeRequestId) {
      return;
    }

    setStatus("");
    setError(error.message || "Произошла ошибка при загрузке данных.");
  }
}

countrySelect.addEventListener("change", (event) => {
  loadBuildings(event.target.value);
});

async function initialize() {
  setStatus("Загрузка данных...");

  try {
    await loadCountries();
    await loadBuildings(countrySelect.value);
  } catch (error) {
    setStatus("");
    setError(error.message || "Не удалось инициализировать приложение.");
  }
}

initialize();

