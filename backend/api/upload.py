from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import os
import uuid
from database.db import get_db
from services.route_service import RouteService
from services.gpx_parser import GPXParser
from schemas.route import RouteCreate

router = APIRouter()

UPLOAD_DIR = "/root/.openclaw/workspace/projects/traveshare/data/gpx"


@router.post("/routes/upload")
async def upload_gpx(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    type: Optional[str] = Form(None),
    difficulty: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """Upload a GPX file and create a route."""
    if not file.filename.endswith(".gpx"):
        raise HTTPException(status_code=400, detail="Only .gpx files are supported")

    # Read file content
    content = await file.read()
    gpx_text = content.decode("utf-8")

    # Parse GPX
    try:
        parser = GPXParser(gpx_text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid GPX: {str(e)}")

    metadata = parser.get_metadata()
    route_name = name or metadata["name"]

    # Save file to disk
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.gpx"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "w") as f:
        f.write(gpx_text)

    # Create route
    service = RouteService(db)
    route_data = RouteCreate(
        name=route_name,
        type=type,
        difficulty=difficulty,
        distance_km=metadata["distance_km"],
        elevation_gain_m=metadata["elevation_gain_m"],
        duration_min=metadata["duration_min"],
        tags=tags,
        source="user",
    )

    route_id = await service.create_route(
        route_data=route_data,
        gpx_path=filepath,
        gpx_data=gpx_text,
        location_wkt=parser.get_start_point_wkt(),
        bounds_wkt=parser.get_bounds_wkt(),
    )

    return JSONResponse({
        "code": 0,
        "data": {
            "id": route_id,
            "name": route_name,
            "message": "上传成功",
        },
    })


@router.get("/routes/{route_id}")
async def get_route(
    route_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get route details."""
    service = RouteService(db)
    route = await service.get_route(route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")

    return {
        "code": 0,
        "data": {
            "id": route.id,
            "name": route.name,
            "type": route.type,
            "difficulty": route.difficulty,
            "distance_km": float(route.distance_km) if route.distance_km else None,
            "elevation_gain_m": route.elevation_gain_m,
            "duration_min": route.duration_min,
            "tags": route.tags,
            "source": route.source,
            "created_at": route.created_at.isoformat() if route.created_at else None,
        },
    }


@router.get("/routes/{route_id}/gpx")
async def get_route_gpx(
    route_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get GPX data for a route."""
    service = RouteService(db)
    gpx_data = await service.get_gpx_data(route_id)
    if not gpx_data:
        raise HTTPException(status_code=404, detail="Route or GPX not found")

    return JSONResponse({"code": 0, "data": {"gpx": gpx_data}})
