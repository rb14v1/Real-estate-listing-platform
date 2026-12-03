"""
REST API endpoints for property listings with ownership enforcement on mutations.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from database import DatabaseUnavailableError, get_properties_collection
from models import (
    DeletePropertyResponse,
    ListingPurpose,
    ListingStatus,
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertySortBy,
    PropertyType,
    PropertyUpdate,
    UserPublic,
)
from services.auth_service import get_current_user
from services.property_service import (
    InvalidFilterError,
    InvalidPropertyIdError,
    PropertyNotFoundError,
    PropertyPermissionError,
    create_property,
    delete_property,
    get_property_by_id,
    list_properties,
    update_property,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/properties", tags=["Properties"])


def _handle_db_error(exc: Exception) -> HTTPException:
    """Convert database exceptions into safe 503 responses without leaking credentials."""
    if isinstance(exc, DatabaseUnavailableError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    logger.error("Database operation failed: %s", type(exc).__name__)
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Database service is currently unavailable. Please verify MongoDB connectivity.",
    )


@router.get("", response_model=PropertyListResponse)
def get_properties_endpoint(
    search: Optional[str] = Query(default=None, max_length=120, description="Search title or location"),
    property_type: Optional[PropertyType] = Query(default=None, description="Filter by property type"),
    listing_purpose: Optional[ListingPurpose] = Query(default=None, description="Filter by sale or rent"),
    min_price: Optional[float] = Query(default=None, ge=0, description="Minimum price in INR"),
    max_price: Optional[float] = Query(default=None, ge=0, description="Maximum price in INR"),
    bedrooms: Optional[int] = Query(default=None, ge=0, le=50, description="Exact number of bedrooms"),
    min_bedrooms: Optional[int] = Query(default=None, ge=0, le=50, description="Minimum number of bedrooms"),
    min_area: Optional[float] = Query(default=None, ge=0, description="Minimum area in sq. ft."),
    max_area: Optional[float] = Query(default=None, ge=0, description="Maximum area in sq. ft."),
    listing_status: Optional[ListingStatus] = Query(default=None, description="Filter by verification status"),
    sort_by: PropertySortBy = Query(default=PropertySortBy.NEWEST, description="Sort order"),
    collection: Collection = Depends(get_properties_collection),
) -> PropertyListResponse:
    """Retrieve all property listings with optional search, filter, and sort parameters."""
    try:
        return list_properties(
            collection=collection,
            search=search,
            property_type=property_type,
            listing_purpose=listing_purpose,
            min_price=min_price,
            max_price=max_price,
            bedrooms=bedrooms,
            min_bedrooms=min_bedrooms,
            min_area=min_area,
            max_area=max_area,
            listing_status=listing_status,
            sort_by=sort_by,
        )
    except InvalidFilterError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (DatabaseUnavailableError, PyMongoError) as exc:
        raise _handle_db_error(exc) from exc


@router.get("/{property_id}", response_model=PropertyResponse)
def get_property_endpoint(
    property_id: str,
    collection: Collection = Depends(get_properties_collection),
) -> PropertyResponse:
    """Retrieve detailed information for a single property by ID."""
    try:
        return get_property_by_id(collection=collection, property_id=property_id)
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DatabaseUnavailableError, PyMongoError) as exc:
        raise _handle_db_error(exc) from exc


@router.post("", response_model=PropertyResponse, status_code=status.HTTP_201_CREATED)
def create_property_endpoint(
    payload: PropertyCreate,
    current_user: UserPublic = Depends(get_current_user),
    collection: Collection = Depends(get_properties_collection),
) -> PropertyResponse:
    """Validate and create a new property listing owned by the authenticated user."""
    try:
        return create_property(
            collection=collection,
            payload=payload,
            current_user=current_user,
        )
    except (DatabaseUnavailableError, PyMongoError) as exc:
        raise _handle_db_error(exc) from exc


@router.put("/{property_id}", response_model=PropertyResponse)
def update_property_endpoint(
    property_id: str,
    payload: PropertyUpdate,
    current_user: UserPublic = Depends(get_current_user),
    collection: Collection = Depends(get_properties_collection),
) -> PropertyResponse:
    """Update an existing property listing after verifying authentication and ownership."""
    try:
        return update_property(
            collection=collection,
            property_id=property_id,
            payload=payload,
            current_user=current_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except InvalidFilterError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DatabaseUnavailableError, PyMongoError) as exc:
        raise _handle_db_error(exc) from exc


@router.delete("/{property_id}", response_model=DeletePropertyResponse)
def delete_property_endpoint(
    property_id: str,
    current_user: UserPublic = Depends(get_current_user),
    collection: Collection = Depends(get_properties_collection),
) -> DeletePropertyResponse:
    """Delete a property listing only if owned by the authenticated user (or authorized admin)."""
    try:
        deleted_id = delete_property(
            collection=collection,
            property_id=property_id,
            current_user=current_user,
        )
        return DeletePropertyResponse(
            message="Property listing deleted successfully.",
            deleted_id=deleted_id,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DatabaseUnavailableError, PyMongoError) as exc:
        raise _handle_db_error(exc) from exc
