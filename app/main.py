from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.services.dbsm_loader import (
    DataFileNotFoundError,
    DataReadError,
    LayerResolutionError,
    NoBuildingsFoundError,
    UnknownCountryError,
    dbsm_loader,
)


app = FastAPI(title="DBSM Buildings Viewer", debug=settings.debug)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/countries")
def get_countries() -> list[dict[str, str]]:
    return dbsm_loader.get_available_countries()


@app.get("/api/buildings")
def get_buildings(country: str = Query(..., description="Country code")) -> dict:
    try:
        return dbsm_loader.load_buildings_geojson(country)
    except UnknownCountryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DataFileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoBuildingsFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except LayerResolutionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DataReadError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

