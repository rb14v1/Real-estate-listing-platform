"""Business logic for submitting and reading property enquiries securely."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pymongo import DESCENDING
from pymongo.collection import Collection

from models import (
    EnquiryCreate,
    EnquiryListResponse,
    EnquiryResponse,
    UserPublic,
    UserRole,
)
from services.property_service import (
    PropertyNotFoundError,
    PropertyPermissionError,
    parse_object_id,
)


def serialize_enquiry(document: Dict[str, Any]) -> EnquiryResponse:
    """Convert a MongoDB enquiry document into an EnquiryResponse."""
    return EnquiryResponse(
        id=str(document["_id"]),
        property_id=document["property_id"],
        property_title=document["property_title"],
        property_location=document["property_location"],
        owner_id=document.get("owner_id"),
        sender_user_id=document.get("sender_user_id"),
        sender_name=document["sender_name"],
        sender_email=document["sender_email"],
        sender_phone=document["sender_phone"],
        message=document["message"],
        created_at=document["created_at"],
    )


def create_enquiry(
    enquiries_collection: Collection,
    properties_collection: Collection,
    property_id: str,
    payload: EnquiryCreate,
    sender_user: Optional[UserPublic] = None,
) -> EnquiryResponse:
    """Validate and save a buyer/renter enquiry against an existing property in MongoDB."""
    object_id = parse_object_id(property_id)
    property_doc = properties_collection.find_one({"_id": object_id})
    if property_doc is None:
        raise PropertyNotFoundError("Property not found.")

    document = {
        "property_id": str(property_doc["_id"]),
        "property_title": property_doc["title"],
        "property_location": property_doc["location"],
        "owner_id": property_doc.get("owner_id"),
        "sender_user_id": sender_user.id if sender_user else None,
        "sender_name": payload.sender_name,
        "sender_email": payload.sender_email,
        "sender_phone": payload.sender_phone,
        "message": payload.message,
        "created_at": datetime.now(timezone.utc),
    }

    result = enquiries_collection.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_enquiry(document)


def list_owner_enquiries(
    enquiries_collection: Collection,
    current_user: UserPublic,
) -> EnquiryListResponse:
    """Return enquiries addressed to listings owned by the authenticated user."""
    query: Dict[str, Any] = (
        {}
        if current_user.role == UserRole.ADMIN
        else {"owner_id": current_user.id}
    )
    cursor = enquiries_collection.find(query).sort("created_at", DESCENDING)
    items = [serialize_enquiry(doc) for doc in cursor]
    return EnquiryListResponse(enquiries=items, total=len(items))


def list_property_enquiries(
    enquiries_collection: Collection,
    properties_collection: Collection,
    property_id: str,
    current_user: UserPublic,
) -> EnquiryListResponse:
    """Return enquiries for a specific property only to its owner (or an admin)."""
    object_id = parse_object_id(property_id)
    property_doc = properties_collection.find_one({"_id": object_id})
    if property_doc is None:
        raise PropertyNotFoundError("Property not found.")

    owner_id = property_doc.get("owner_id")
    if current_user.role != UserRole.ADMIN and (not owner_id or str(owner_id) != current_user.id):
        raise PropertyPermissionError(
            "You are not authorized to view enquiries for this property."
        )

    cursor = enquiries_collection.find({"property_id": str(object_id)}).sort(
        "created_at", DESCENDING
    )
    items = [serialize_enquiry(doc) for doc in cursor]
    return EnquiryListResponse(enquiries=items, total=len(items))
