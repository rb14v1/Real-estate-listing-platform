"""Wishlist REST API endpoints for saving and retrieving favorite properties."""

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from database import get_properties_collection, get_wishlists_collection
from models import UserPublic, WishlistActionResponse, WishlistResponse
from services.auth_service import get_current_user
from services.property_service import InvalidPropertyIdError, PropertyNotFoundError
from services.wishlist_service import (
    add_to_wishlist,
    get_user_wishlist,
    remove_from_wishlist,
)

router = APIRouter(prefix="/api/wishlist", tags=["Wishlist"])


@router.get("", response_model=WishlistResponse)
def get_wishlist_endpoint(
    current_user: UserPublic = Depends(get_current_user),
    wishlists_collection: Collection = Depends(get_wishlists_collection),
    properties_collection: Collection = Depends(get_properties_collection),
) -> WishlistResponse:
    """Return the authenticated user's saved property IDs and property listings."""
    return get_user_wishlist(
        wishlists_collection=wishlists_collection,
        properties_collection=properties_collection,
        current_user=current_user,
    )


@router.post("/{property_id}", response_model=WishlistActionResponse, status_code=status.HTTP_201_CREATED)
def add_wishlist_endpoint(
    property_id: str,
    current_user: UserPublic = Depends(get_current_user),
    wishlists_collection: Collection = Depends(get_wishlists_collection),
    properties_collection: Collection = Depends(get_properties_collection),
) -> WishlistActionResponse:
    """Save a property listing to the authenticated user's wishlist."""
    try:
        return add_to_wishlist(
            wishlists_collection=wishlists_collection,
            properties_collection=properties_collection,
            property_id=property_id,
            current_user=current_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{property_id}", response_model=WishlistActionResponse)
def remove_wishlist_endpoint(
    property_id: str,
    current_user: UserPublic = Depends(get_current_user),
    wishlists_collection: Collection = Depends(get_wishlists_collection),
) -> WishlistActionResponse:
    """Remove a property listing from the authenticated user's wishlist."""
    try:
        return remove_from_wishlist(
            wishlists_collection=wishlists_collection,
            property_id=property_id,
            current_user=current_user,
        )
    except InvalidPropertyIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
