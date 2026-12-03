"""Pydantic schemas for property validation, filtering, wishlist, enquiries, geocoding, and auth."""

import re
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class UserRole(str, Enum):
    """Application user roles."""

    OWNER = "owner"
    AGENT = "agent"
    ADMIN = "admin"


class RegisterRole(str, Enum):
    """Roles allowed during public self-registration (never admin)."""

    OWNER = "owner"
    AGENT = "agent"


_EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")


class PropertyType(str, Enum):
    """Supported property categories."""

    APARTMENT = "Apartment"
    HOUSE = "House"
    VILLA = "Villa"
    PLOT = "Plot"
    COMMERCIAL = "Commercial"


class ListingPurpose(str, Enum):
    """Whether the property is listed for sale or rent."""

    SALE = "sale"
    RENT = "rent"


class PropertySortBy(str, Enum):
    """Supported property listing sort orders."""

    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    AREA_ASC = "area_asc"
    AREA_DESC = "area_desc"


class ListingStatus(str, Enum):
    """Verification lifecycle status for listings."""

    SUBMITTED = "submitted"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"


class SourceType(str, Enum):
    """Source or submitter category for listings."""

    SAMPLE = "sample"
    OWNER = "owner"
    AGENT = "agent"


def _validate_http_url(value: str) -> str:
    """Ensure image URLs use a valid HTTP or HTTPS scheme with a hostname."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Image URL is required.")

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Image URL must be a valid http:// or https:// URL.")
    return cleaned


def _normalize_image_urls(primary_url: Optional[str], extra_urls: Optional[List[str]]) -> List[str]:
    """Validate and deduplicate up to 10 image URLs while preserving order."""
    merged: List[str] = []
    seen = set()

    candidates: List[str] = []
    if primary_url and primary_url.strip():
        candidates.append(primary_url)
    if extra_urls:
        candidates.extend(extra_urls)

    for raw in candidates:
        if not raw or not raw.strip():
            continue
        validated = _validate_http_url(raw)
        if validated not in seen:
            seen.add(validated)
            merged.append(validated)

    if len(merged) > 10:
        raise ValueError("A maximum of 10 property images is allowed.")
    return merged


class PropertyBase(BaseModel):
    """Shared validation rules for creating and updating properties."""

    title: str = Field(..., min_length=3, max_length=150, description="Listing title")
    location: str = Field(..., min_length=2, max_length=150, description="City or locality")
    price: float = Field(..., gt=0, le=100_000_000_000, description="Price in INR (₹)")
    property_type: PropertyType = Field(..., description="Category of property")
    listing_purpose: ListingPurpose = Field(
        default=ListingPurpose.SALE,
        description="Sale or rent classification",
    )
    bedrooms: int = Field(..., ge=0, le=50, description="Number of bedrooms")
    bathrooms: int = Field(..., ge=0, le=50, description="Number of bathrooms")
    area_sqft: float = Field(..., gt=0, le=10_000_000, description="Area in square feet")
    description: str = Field(..., min_length=10, max_length=3000, description="Detailed description")
    image_url: Optional[str] = Field(default=None, max_length=2048, description="Primary cover image URL")
    image_urls: List[str] = Field(
        default_factory=list,
        max_length=10,
        description="Gallery of up to 10 property image URLs",
    )
    latitude: Optional[float] = Field(default=None, ge=-90, le=90, description="WGS84 latitude")
    longitude: Optional[float] = Field(default=None, ge=-180, le=180, description="WGS84 longitude")
    listing_status: ListingStatus = Field(
        default=ListingStatus.SUBMITTED,
        description="Verification workflow status",
    )
    source_type: SourceType = Field(
        default=SourceType.OWNER,
        description="Listing submitter role or sample marker",
    )
    is_sample: bool = Field(
        default=False,
        description="Indicates demonstration sample data",
    )
    contact_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Optional owner or agent name",
    )

    @field_validator("title", "location", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank strings."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("contact_name")
    @classmethod
    def strip_optional_contact(cls, value: Optional[str]) -> Optional[str]:
        """Trim optional contact name and convert empty strings to None."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_images_and_coordinates(self):
        """Ensure at least one valid HTTP/HTTPS image URL and valid coordinate pairing."""
        normalized = _normalize_image_urls(self.image_url, self.image_urls)
        if not normalized:
            raise ValueError("At least one valid property image URL is required.")
        self.image_url = normalized[0]
        self.image_urls = normalized

        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        return self


class PropertyCreate(PropertyBase):
    """Payload expected when creating a new property listing."""


class PropertyUpdate(BaseModel):
    """Payload expected when updating an existing property listing."""

    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    price: Optional[float] = Field(default=None, gt=0, le=100_000_000_000)
    property_type: Optional[PropertyType] = None
    listing_purpose: Optional[ListingPurpose] = None
    bedrooms: Optional[int] = Field(default=None, ge=0, le=50)
    bathrooms: Optional[int] = Field(default=None, ge=0, le=50)
    area_sqft: Optional[float] = Field(default=None, gt=0, le=10_000_000)
    description: Optional[str] = Field(default=None, min_length=10, max_length=3000)
    image_url: Optional[str] = Field(default=None, max_length=2048)
    image_urls: Optional[List[str]] = Field(default=None, max_length=10)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    listing_status: Optional[ListingStatus] = None
    source_type: Optional[SourceType] = None
    contact_name: Optional[str] = Field(default=None, max_length=100)

    @field_validator("title", "location", "description")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        """Trim whitespace when optional text fields are provided."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("contact_name")
    @classmethod
    def strip_optional_contact(cls, value: Optional[str]) -> Optional[str]:
        """Trim optional contact name."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_images_and_coordinates_on_update(self):
        """Validate image URLs and coordinate pairs if supplied during update."""
        fields_set = self.model_fields_set
        if "image_url" in fields_set or "image_urls" in fields_set:
            normalized = _normalize_image_urls(self.image_url, self.image_urls)
            if not normalized:
                raise ValueError("At least one valid property image URL is required.")
            self.image_url = normalized[0]
            self.image_urls = normalized

        has_lat = "latitude" in fields_set
        has_lng = "longitude" in fields_set
        if has_lat != has_lng or (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be updated together.")
        return self


class PropertyResponse(BaseModel):
    """Public property representation returned by API endpoints."""

    id: str
    title: str
    location: str
    price: float
    property_type: PropertyType
    listing_purpose: ListingPurpose = ListingPurpose.SALE
    bedrooms: int
    bathrooms: int
    area_sqft: float
    description: str
    image_url: str
    image_urls: List[str] = Field(default_factory=list)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    listing_status: ListingStatus = ListingStatus.SUBMITTED
    source_type: SourceType = SourceType.OWNER
    is_sample: bool = False
    owner_id: Optional[str] = None
    contact_name: Optional[str] = None
    review_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PropertyListResponse(BaseModel):
    """Response envelope for listing and searching properties."""

    properties: List[PropertyResponse]
    total: int


class DeletePropertyResponse(BaseModel):
    """Confirmation payload returned after deleting a property."""

    message: str
    deleted_id: str


class GeocodeResult(BaseModel):
    """Response payload for free OpenStreetMap Nominatim geocoding."""

    query: str
    latitude: float
    longitude: float
    display_name: str
    attribution: str


class HealthResponse(BaseModel):
    """API and database health status."""

    status: str
    database: str
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserRegister(BaseModel):
    """Payload for creating a new owner or agent account."""

    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: RegisterRole = Field(default=RegisterRole.OWNER)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not _EMAIL_REGEX.match(cleaned):
            raise ValueError("Please enter a valid email address.")
        return cleaned


class UserLogin(BaseModel):
    """Payload for authenticating an existing user."""

    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserPublic(BaseModel):
    """Publicly safe representation of an authenticated user."""

    id: str
    name: str
    email: str
    role: UserRole
    created_at: datetime


class AuthTokenResponse(BaseModel):
    """JWT access token and authenticated user profile."""

    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class WishlistActionResponse(BaseModel):
    """Response returned when saving or removing a property from a wishlist."""

    message: str
    property_id: str
    saved: bool


class WishlistResponse(BaseModel):
    """Saved property IDs and hydrated listings for the authenticated user."""

    property_ids: List[str]
    properties: List[PropertyResponse]
    total: int


class EnquiryCreate(BaseModel):
    """Validated enquiry payload submitted for a property listing."""

    sender_name: str = Field(..., min_length=2, max_length=100)
    sender_email: str = Field(..., min_length=5, max_length=150)
    sender_phone: str = Field(..., min_length=7, max_length=20)
    message: str = Field(..., min_length=10, max_length=1500)

    @field_validator("sender_name", "message")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("sender_email")
    @classmethod
    def validate_sender_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not _EMAIL_REGEX.match(cleaned):
            raise ValueError("Please enter a valid email address.")
        return cleaned

    @field_validator("sender_phone")
    @classmethod
    def validate_sender_phone(cls, value: str) -> str:
        cleaned = value.strip()
        if not _PHONE_REGEX.match(cleaned):
            raise ValueError("Please enter a valid phone number (7-20 digits/characters).")
        return cleaned


class EnquiryResponse(BaseModel):
    """Saved enquiry record returned to the listing owner."""

    id: str
    property_id: str
    property_title: str
    property_location: str
    owner_id: Optional[str] = None
    sender_user_id: Optional[str] = None
    sender_name: str
    sender_email: str
    sender_phone: str
    message: str
    created_at: datetime


class EnquiryListResponse(BaseModel):
    """Collection of enquiries visible to the authorized owner."""

    enquiries: List[EnquiryResponse]
    total: int


class AdminReviewDecision(str, Enum):
    """Allowed admin verification review decisions."""

    VERIFIED = "verified"
    REJECTED = "rejected"
    PENDING_VERIFICATION = "pending_verification"


class AdminReviewRequest(BaseModel):
    """Payload for an authorized administrator to approve or reject a listing."""

    decision: AdminReviewDecision
    review_notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("review_notes")
    @classmethod
    def clean_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ImageUploadResponse(BaseModel):
    """Response payload after uploading a validated property photo."""

    url: str
    filename: str
    content_type: str
    size_bytes: int
