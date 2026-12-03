"""Wishlist persistence service storing saved properties per authenticated user."""

from datetime import datetime, timezone
from typing import List

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.collection import Collection

from models import UserPublic, WishlistActionResponse, WishlistResponse
from services.property_service import PropertyNotFoundError, parse_object_id, serialize_property


def get_user_wishlist(
    wishlists_collection: Collection,
    properties_collection: Collection,
    current_user: UserPublic,
) -> WishlistResponse:
    """Return saved property IDs and existing property documents for the current user."""
    saved_records = list(
        wishlists_collection.find({"user_id": current_user.id}).sort("created_at", DESCENDING)
    )
    if not saved_records:
        return WishlistResponse(property_ids=[], properties=[], total=0)

    ordered_ids: List[str] = [str(item["property_id"]) for item in saved_records]
    valid_object_ids = [ObjectId(pid) for pid in ordered_ids if ObjectId.is_valid(pid)]

    docs_by_id = {
        str(doc["_id"]): doc
        for doc in properties_collection.find({"_id": {"$in": valid_object_ids}})
    }

    properties = []
    active_ids = []
    for pid in ordered_ids:
        doc = docs_by_id.get(pid)
        if doc is not None:
            active_ids.append(pid)
            properties.append(serialize_property(doc))

    return WishlistResponse(
        property_ids=active_ids,
        properties=properties,
        total=len(properties),
    )


def add_to_wishlist(
    wishlists_collection: Collection,
    properties_collection: Collection,
    property_id: str,
    current_user: UserPublic,
) -> WishlistActionResponse:
    """Save a property ID to the authenticated user's MongoDB wishlist."""
    object_id = parse_object_id(property_id)
    if properties_collection.find_one({"_id": object_id}) is None:
        raise PropertyNotFoundError("Property not found.")

    wishlists_collection.update_one(
        {"user_id": current_user.id, "property_id": property_id},
        {
            "$setOnInsert": {
                "user_id": current_user.id,
                "property_id": property_id,
                "created_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    return WishlistActionResponse(
        message="Property saved to your wishlist.",
        property_id=property_id,
        saved=True,
    )


def remove_from_wishlist(
    wishlists_collection: Collection,
    property_id: str,
    current_user: UserPublic,
) -> WishlistActionResponse:
    """Remove a property ID from the authenticated user's MongoDB wishlist."""
    parse_object_id(property_id)
    wishlists_collection.delete_one({"user_id": current_user.id, "property_id": property_id})
    return WishlistActionResponse(
        message="Property removed from your wishlist.",
        property_id=property_id,
        saved=False,
    )
