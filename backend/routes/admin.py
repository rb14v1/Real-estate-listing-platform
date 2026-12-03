"""Administrator-only listing verification and review routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.collection import Collection

from database import get_properties_collection
from models import (
    AdminReviewRequest,
    ListingStatus,
    PropertyListResponse,
    PropertyResponse,
    UserPublic,
)
from services.auth_service import require_admin
from services.property_service import (
    InvalidFilterError,
    InvalidPropertyIdError,
    PropertyNotFoundError,
    PropertyPermissionError,
    review_property_listing,
    serialize_property,
)

router = APIRouter(prefix="/api/admin/listings", tags=["Admin Verification"])


@router.get("", response_model=PropertyListResponse)
def list_admin_review_queue(
    listing_status: Optional[ListingStatus] = Query(default=None),
    include_samples: bool = Query(default=False),
    _admin_user: UserPublic = Depends(require_admin),
    collection: Collection = Depends(get_properties_collection),
) -> PropertyListResponse:
    """List submitted properties for administrator verification review."""
    query: dict = {}
    if not include_samples:
        query["is_sample"] = {"$ne": True}
    if listing_status is not None:
        if listing_status == ListingStatus.SUBMITTED:
            query["$or"] = [
                {"listing_status": ListingStatus.SUBMITTED.value},
                {"listing_status": {"$exists": False}},
            ]
        else:
            query["listing_status"] = listing_status.value

    cursor = collection.find(query).sort("created_at", DESCENDING)
    items = [serialize_property(doc) for doc in cursor]
    return PropertyListResponse(properties=items, total=len(items))


@router.patch("/{property_id}/review", response_model=PropertyResponse)
def review_listing_endpoint(
    property_id: str,
    payload: AdminReviewRequest,
    admin_user: UserPublic = Depends(require_admin),
    collection: Collection = Depends(get_properties_collection),
) -> PropertyResponse:
    """Approve or reject a non-sample property listing as an authorized administrator."""
    try:
        return review_property_listing(
            collection=collection,
            property_id=property_id,
            payload=payload,
            admin_user=admin_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except InvalidFilterError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
