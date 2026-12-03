"""Enquiry REST API endpoints for submitting and reading property enquiries."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from database import get_enquiries_collection, get_properties_collection
from models import EnquiryCreate, EnquiryListResponse, EnquiryResponse, UserPublic
from services.auth_service import get_current_user, get_optional_current_user
from services.enquiry_service import (
    create_enquiry,
    list_owner_enquiries,
    list_property_enquiries,
)
from services.property_service import (
    InvalidPropertyIdError,
    PropertyNotFoundError,
    PropertyPermissionError,
)

router = APIRouter(tags=["Enquiries"])


@router.post(
    "/api/properties/{property_id}/enquiries",
    response_model=EnquiryResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_enquiry_endpoint(
    property_id: str,
    payload: EnquiryCreate,
    sender_user: Optional[UserPublic] = Depends(get_optional_current_user),
    enquiries_collection: Collection = Depends(get_enquiries_collection),
    properties_collection: Collection = Depends(get_properties_collection),
) -> EnquiryResponse:
    """Save a contact/enquiry message for a property listing in MongoDB."""
    try:
        return create_enquiry(
            enquiries_collection=enquiries_collection,
            properties_collection=properties_collection,
            property_id=property_id,
            payload=payload,
            sender_user=sender_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/api/enquiries/mine", response_model=EnquiryListResponse)
def get_my_enquiries_endpoint(
    current_user: UserPublic = Depends(get_current_user),
    enquiries_collection: Collection = Depends(get_enquiries_collection),
) -> EnquiryListResponse:
    """Return enquiries received for listings owned by the authenticated user."""
    return list_owner_enquiries(
        enquiries_collection=enquiries_collection,
        current_user=current_user,
    )


@router.get("/api/properties/{property_id}/enquiries", response_model=EnquiryListResponse)
def get_property_enquiries_endpoint(
    property_id: str,
    current_user: UserPublic = Depends(get_current_user),
    enquiries_collection: Collection = Depends(get_enquiries_collection),
    properties_collection: Collection = Depends(get_properties_collection),
) -> EnquiryListResponse:
    """Return enquiries for a single property only to its listing owner (or admin)."""
    try:
        return list_property_enquiries(
            enquiries_collection=enquiries_collection,
            properties_collection=properties_collection,
            property_id=property_id,
            current_user=current_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
