"""On-demand geocoding route backed by OpenStreetMap Nominatim."""

from fastapi import APIRouter, HTTPException, Query, status

from models import GeocodeResult
from services.geocode_service import (
    GeocodeNotFoundError,
    GeocodeServiceUnavailableError,
    geocode_indian_location,
)

router = APIRouter(prefix="/api/geocode", tags=["Geocoding"])


@router.get("", response_model=GeocodeResult)
def geocode_location_endpoint(
    q: str = Query(..., min_length=2, max_length=150, description="Indian locality or address to geocode"),
) -> GeocodeResult:
    """Look up coordinates for a single user-entered Indian location via Nominatim."""
    try:
        return geocode_indian_location(q)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except GeocodeNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GeocodeServiceUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
