from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import geopandas as gpd
import pandas as pd
import pyogrio

from app.config import COUNTRIES, CountryConfig, settings


class DbsmLoaderError(Exception):
    """Base loader error."""


class UnknownCountryError(DbsmLoaderError):
    """Raised when the country code is not configured."""


class DataFileNotFoundError(DbsmLoaderError):
    """Raised when the configured GeoPackage file is missing."""


class LayerResolutionError(DbsmLoaderError):
    """Raised when the source layer cannot be resolved."""


class DataReadError(DbsmLoaderError):
    """Raised when the GeoPackage cannot be read."""


class NoBuildingsFoundError(DbsmLoaderError):
    """Raised when no non-residential buildings were found."""


@dataclass
class CacheEntry:
    file_mtime_ns: int
    payload: dict[str, Any]


class DbsmLoaderService:
    def __init__(self) -> None:
        self._cache: dict[str, CacheEntry] = {}
        self._lock = Lock()

    def get_available_countries(self) -> list[dict[str, str]]:
        return [{"code": country.code, "name": country.name} for country in COUNTRIES.values()]

    def load_buildings_geojson(self, country_code: str) -> dict[str, Any]:
        country = self._get_country(country_code)
        file_path = settings.data_dir / country.file_name

        if not file_path.exists():
            raise DataFileNotFoundError(
                f"Файл данных для страны '{country.name}' не найден: {file_path}"
            )

        file_mtime_ns = file_path.stat().st_mtime_ns

        with self._lock:
            cached = self._cache.get(country.code)
            if cached and cached.file_mtime_ns == file_mtime_ns:
                return cached.payload

        payload = self._read_geojson(file_path)

        with self._lock:
            self._cache[country.code] = CacheEntry(
                file_mtime_ns=file_mtime_ns,
                payload=payload,
            )

        return payload

    def _get_country(self, country_code: str) -> CountryConfig:
        country = COUNTRIES.get(country_code)
        if country is None:
            raise UnknownCountryError(f"Неизвестная страна: '{country_code}'")
        return country

    def _read_geojson(self, file_path: Path) -> dict[str, Any]:
        try:
            layer_name = self._resolve_layer_name(file_path)
        except DbsmLoaderError:
            raise
        except Exception as exc:
            raise DataReadError(f"Не удалось определить слой в файле {file_path.name}") from exc

        try:
            geodataframe = gpd.read_file(file_path, layer=layer_name, engine="pyogrio")
        except Exception as exc:
            raise DataReadError(
                f"Не удалось прочитать слой '{layer_name}' из файла {file_path.name}"
            ) from exc

        if "use" not in geodataframe.columns:
            raise DataReadError(
                f"В слое '{layer_name}' отсутствует обязательное поле 'use'"
            )

        use_series = geodataframe["use"]
        numeric_use_series = use_series if use_series.dtype.kind in {"i", "u", "f"} else None

        if numeric_use_series is None:
            numeric_use_series = pd.to_numeric(use_series, errors="coerce")

        filtered = geodataframe[numeric_use_series == 2].copy()

        if filtered.empty:
            raise NoBuildingsFoundError(
                f"В файле {file_path.name} не найдено ни одного нежилого здания (use = 2)"
            )

        if filtered.crs is None:
            raise DataReadError(
                f"У слоя '{layer_name}' не определена система координат"
            )

        filtered = filtered.to_crs(epsg=4326)
        filtered = filtered[filtered.geometry.notnull() & ~filtered.geometry.is_empty].copy()

        if filtered.empty:
            raise NoBuildingsFoundError(
                f"После преобразования геометрии в {file_path.name} не осталось валидных объектов"
            )

        return filtered.__geo_interface__

    def _resolve_layer_name(self, file_path: Path) -> str:
        try:
            layers = pyogrio.list_layers(file_path)
        except Exception as exc:
            raise DataReadError(f"Не удалось прочитать список слоев из файла {file_path.name}") from exc

        if len(layers) == 0:
            raise LayerResolutionError(f"В файле {file_path.name} не найдено ни одного слоя")

        if len(layers) == 1:
            return str(layers[0][0])

        polygon_layers: list[tuple[str, str]] = []
        for layer_name, geometry_type in layers:
            normalized_geom_type = str(geometry_type or "").lower()
            if "polygon" in normalized_geom_type:
                polygon_layers.append((str(layer_name), str(geometry_type)))

        if len(polygon_layers) == 1:
            return polygon_layers[0][0]

        building_keywords = ("building", "buildings", "gebouw", "gebouwen", "batiment", "batiments")
        named_candidates = [
            layer_name
            for layer_name, _ in polygon_layers
            if any(keyword in layer_name.lower() for keyword in building_keywords)
        ]

        if len(named_candidates) == 1:
            return named_candidates[0]

        if not polygon_layers:
            raise LayerResolutionError(
                f"В файле {file_path.name} не найден слой с полигональной геометрией"
            )

        available_layers = ", ".join(layer_name for layer_name, _ in polygon_layers)
        raise LayerResolutionError(
            f"Не удалось однозначно определить слой зданий в файле {file_path.name}. "
            f"Доступные полигональные слои: {available_layers}"
        )


dbsm_loader = DbsmLoaderService()
