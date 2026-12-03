"""Business logic and MongoDB operations for property listings."""

import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection

from models import (
    AdminReviewRequest,
    ListingPurpose,
    ListingStatus,
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertySortBy,
    PropertyType,
    PropertyUpdate,
    SourceType,
    UserPublic,
    UserRole,
)


class InvalidPropertyIdError(ValueError):
    """Raised when a supplied property ID is not a valid MongoDB ObjectId."""


class PropertyNotFoundError(LookupError):
    """Raised when no property matches the requested ID."""


class InvalidFilterError(ValueError):
    """Raised when search/filter query parameters are logically invalid."""


class PropertyPermissionError(PermissionError):
    """Raised when an authenticated user is not authorized to modify or delete a listing."""


def serialize_property(document: Dict[str, Any]) -> PropertyResponse:
    """Convert a MongoDB document into a PropertyResponse with safe defaults for legacy docs."""
    primary_image = document["image_url"]
    raw_gallery = document.get("image_urls")
    image_urls = list(raw_gallery) if isinstance(raw_gallery, list) and raw_gallery else [primary_image]

    return PropertyResponse(
        id=str(document["_id"]),
        title=document["title"],
        location=document["location"],
        price=document["price"],
        property_type=document["property_type"],
        listing_purpose=document.get("listing_purpose", ListingPurpose.SALE.value),
        bedrooms=document["bedrooms"],
        bathrooms=document["bathrooms"],
        area_sqft=document["area_sqft"],
        description=document["description"],
        image_url=primary_image,
        image_urls=image_urls,
        latitude=document.get("latitude"),
        longitude=document.get("longitude"),
        listing_status=document.get("listing_status", ListingStatus.SUBMITTED.value),
        source_type=document.get("source_type", SourceType.OWNER.value),
        is_sample=bool(document.get("is_sample", False)),
        owner_id=document.get("owner_id"),
        contact_name=document.get("contact_name"),
        review_notes=document.get("review_notes"),
        reviewed_by=document.get("reviewed_by"),
        reviewed_at=document.get("reviewed_at"),
        created_at=document["created_at"],
    )


def parse_object_id(property_id: str) -> ObjectId:
    """Validate and convert a string ID into a MongoDB ObjectId."""
    if not ObjectId.is_valid(property_id):
        raise InvalidPropertyIdError("Invalid property ID format.")
    return ObjectId(property_id)


def _assert_can_manage_property(document: Dict[str, Any], current_user: UserPublic) -> None:
    """Enforce ownership and sample-protection checks on the backend."""
    if current_user.role == UserRole.ADMIN:
        return

    if bool(document.get("is_sample", False)) or document.get("source_type") == SourceType.SAMPLE.value:
        raise PropertyPermissionError(
            "Sample demo listings are protected and cannot be modified or deleted by owners."
        )

    owner_id = document.get("owner_id")
    if not owner_id:
        raise PropertyPermissionError(
            "This listing does not belong to your account and cannot be modified or deleted."
        )

    if str(owner_id) != current_user.id:
        raise PropertyPermissionError(
            "You do not have permission to modify or delete another user's listing."
        )


def build_property_query(
    search: Optional[str] = None,
    property_type: Optional[PropertyType] = None,
    listing_purpose: Optional[ListingPurpose] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    bedrooms: Optional[int] = None,
    min_bedrooms: Optional[int] = None,
    min_area: Optional[float] = None,
    max_area: Optional[float] = None,
    listing_status: Optional[ListingStatus] = None,
) -> Dict[str, Any]:
    """
    Build a safe MongoDB filter query from validated filter arguments.

    User-supplied search text is escaped with `re.escape` to prevent regex injection.
    """
    if min_price is not None and max_price is not None and min_price > max_price:
        raise InvalidFilterError("Minimum price cannot be greater than maximum price.")

    if min_area is not None and max_area is not None and min_area > max_area:
        raise InvalidFilterError("Minimum area cannot be greater than maximum area.")

    conditions = []

    if search and search.strip():
        escaped_pattern = re.escape(search.strip())
        regex_filter = {"$regex": escaped_pattern, "$options": "i"}
        conditions.append(
            {
                "$or": [
                    {"title": regex_filter},
                    {"location": regex_filter},
                ]
            }
        )

    if property_type is not None:
        conditions.append({"property_type": property_type.value})

    if listing_purpose is not None:
        if listing_purpose == ListingPurpose.SALE:
            conditions.append(
                {
                    "$or": [
                        {"listing_purpose": ListingPurpose.SALE.value},
                        {"listing_purpose": {"$exists": False}},
                    ]
                }
            )
        else:
            conditions.append({"listing_purpose": listing_purpose.value})

    if min_price is not None or max_price is not None:
        price_filter: Dict[str, float] = {}
        if min_price is not None:
            price_filter["$gte"] = min_price
        if max_price is not None:
            price_filter["$lte"] = max_price
        conditions.append({"price": price_filter})

    if min_area is not None or max_area is not None:
        area_filter: Dict[str, float] = {}
        if min_area is not None:
            area_filter["$gte"] = min_area
        if max_area is not None:
            area_filter["$lte"] = max_area
        conditions.append({"area_sqft": area_filter})

    if bedrooms is not None:
        conditions.append({"bedrooms": bedrooms})
    elif min_bedrooms is not None:
        conditions.append({"bedrooms": {"$gte": min_bedrooms}})

    if listing_status is not None:
        if listing_status == ListingStatus.SUBMITTED:
            conditions.append(
                {
                    "$or": [
                        {"listing_status": ListingStatus.SUBMITTED.value},
                        {"listing_status": {"$exists": False}},
                    ]
                }
            )
        else:
            conditions.append({"listing_status": listing_status.value})

    if not conditions:
        return {}
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def _resolve_sort_spec(sort_by: PropertySortBy) -> list[tuple[str, int]]:
    """Map validated sort enum values to MongoDB sort tuples."""
    mapping = {
        PropertySortBy.NEWEST: [("created_at", DESCENDING)],
        PropertySortBy.PRICE_ASC: [("price", ASCENDING), ("created_at", DESCENDING)],
        PropertySortBy.PRICE_DESC: [("price", DESCENDING), ("created_at", DESCENDING)],
        PropertySortBy.AREA_ASC: [("area_sqft", ASCENDING), ("created_at", DESCENDING)],
        PropertySortBy.AREA_DESC: [("area_sqft", DESCENDING), ("created_at", DESCENDING)],
    }
    return mapping.get(sort_by, [("created_at", DESCENDING)])


def list_properties(
    collection: Collection,
    search: Optional[str] = None,
    property_type: Optional[PropertyType] = None,
    listing_purpose: Optional[ListingPurpose] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    bedrooms: Optional[int] = None,
    min_bedrooms: Optional[int] = None,
    min_area: Optional[float] = None,
    max_area: Optional[float] = None,
    listing_status: Optional[ListingStatus] = None,
    sort_by: PropertySortBy = PropertySortBy.NEWEST,
) -> PropertyListResponse:
    """Retrieve properties matching optional search, filter, and sort criteria."""
    query = build_property_query(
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
    )

    sort_spec = _resolve_sort_spec(sort_by)
    cursor = collection.find(query).sort(sort_spec)
    properties = [serialize_property(doc) for doc in cursor]
    return PropertyListResponse(properties=properties, total=len(properties))


def get_property_by_id(collection: Collection, property_id: str) -> PropertyResponse:
    """Fetch a single property by its ObjectId string."""
    object_id = parse_object_id(property_id)
    document = collection.find_one({"_id": object_id})
    if document is None:
        raise PropertyNotFoundError("Property not found.")
    return serialize_property(document)


def create_property(
    collection: Collection,
    payload: PropertyCreate,
    current_user: UserPublic,
) -> PropertyResponse:
    """
    Persist a new property listing in MongoDB owned by `current_user`.

    Ownership (`owner_id`) is derived strictly from the authenticated user,
    and ordinary owners/agents cannot self-mark listings as verified or rejected.
    """
    document = payload.model_dump(mode="json")
    document["owner_id"] = current_user.id
    document["is_sample"] = False
    if current_user.role in (UserRole.OWNER, UserRole.AGENT):
        document["source_type"] = current_user.role.value
    elif document.get("source_type") == SourceType.SAMPLE.value:
        document["source_type"] = SourceType.OWNER.value

    if not document.get("contact_name"):
        document["contact_name"] = current_user.name

    if (
        current_user.role != UserRole.ADMIN
        and document.get("listing_status") in (ListingStatus.VERIFIED.value, ListingStatus.REJECTED.value)
    ):
        document["listing_status"] = ListingStatus.PENDING_VERIFICATION.value

    document["created_at"] = datetime.now(timezone.utc)

    result = collection.insert_one(document)
    created_doc = collection.find_one({"_id": result.inserted_id})
    if created_doc is None:
        document["_id"] = result.inserted_id
        return serialize_property(document)
    return serialize_property(created_doc)


def update_property(
    collection: Collection,
    property_id: str,
    payload: PropertyUpdate,
    current_user: UserPublic,
) -> PropertyResponse:
    """Update fields on an existing property listing after verifying ownership."""
    object_id = parse_object_id(property_id)
    existing_doc = collection.find_one({"_id": object_id})
    if existing_doc is None:
        raise PropertyNotFoundError("Property not found.")

    _assert_can_manage_property(existing_doc, current_user)

    update_fields = payload.model_dump(mode="json", exclude_unset=True)
    if not update_fields:
        raise InvalidFilterError("At least one field must be provided to update.")

    if (
        current_user.role != UserRole.ADMIN
        and update_fields.get("listing_status")
        in (ListingStatus.VERIFIED.value, ListingStatus.REJECTED.value)
    ):
        raise PropertyPermissionError(
            "Only an authorized administrator can approve or reject a listing."
        )

    collection.update_one({"_id": object_id}, {"$set": update_fields})
    updated_doc = collection.find_one({"_id": object_id})
    if updated_doc is None:
        raise PropertyNotFoundError("Property not found.")
    return serialize_property(updated_doc)


def review_property_listing(
    collection: Collection,
    property_id: str,
    payload: AdminReviewRequest,
    admin_user: UserPublic,
) -> PropertyResponse:
    """Approve or reject a non-sample listing as an authorized administrator."""
    if admin_user.role != UserRole.ADMIN:
        raise PropertyPermissionError("Administrator privileges are required.")

    object_id = parse_object_id(property_id)
    existing_doc = collection.find_one({"_id": object_id})
    if existing_doc is None:
        raise PropertyNotFoundError("Property not found.")

    if bool(existing_doc.get("is_sample", False)) or existing_doc.get("source_type") == SourceType.SAMPLE.value:
        raise InvalidFilterError(
            "Sample demo listings cannot be marked as verified genuine properties."
        )

    update_doc = {
        "listing_status": payload.decision.value,
        "review_notes": payload.review_notes,
        "reviewed_by": admin_user.id,
        "reviewed_at": datetime.now(timezone.utc),
    }
    collection.update_one({"_id": object_id}, {"$set": update_doc})
    updated_doc = collection.find_one({"_id": object_id})
    if updated_doc is None:
        raise PropertyNotFoundError("Property not found.")
    return serialize_property(updated_doc)


def delete_property(
    collection: Collection,
    property_id: str,
    current_user: UserPublic,
) -> str:
    """Delete a property listing after verifying authentication, ownership, and protection rules."""
    object_id = parse_object_id(property_id)
    existing_doc = collection.find_one({"_id": object_id})
    if existing_doc is None:
        raise PropertyNotFoundError("Property not found.")

    _assert_can_manage_property(existing_doc, current_user)

    result = collection.delete_one({"_id": object_id})
    if result.deleted_count == 0:
        raise PropertyNotFoundError("Property not found.")
    return property_id
