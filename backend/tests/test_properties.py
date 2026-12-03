"""Pytest suite for EstateFinder API, authentication, ownership, and deletion security."""

from datetime import datetime, timezone
from unittest.mock import patch

import mongomock
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo.errors import (
    ConfigurationError,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)

from config import BACKEND_DIR, ENV_FILE_PATH, Settings
from database import (
    DatabaseManager,
    DatabaseUnavailableError,
    get_enquiries_collection,
    get_properties_collection,
    get_users_collection,
    get_wishlists_collection,
)
from main import app
from models import GeocodeResult, UserRole
from services.auth_service import create_access_token, hash_password, serialize_user
from services.geocode_service import GeocodeNotFoundError, GeocodeServiceUnavailableError


@pytest.fixture()
def mock_db():
    """Provide isolated in-memory MongoDB collections for each test."""
    client = mongomock.MongoClient()
    db = client["test_real_estate_db"]
    yield db["properties"], db["users"], db["wishlists"], db["enquiries"]
    client.close()


@pytest.fixture()
def mock_collection(mock_db):
    return mock_db[0]


@pytest.fixture()
def client(mock_db):
    """FastAPI TestClient wired to the isolated mock MongoDB collections."""
    properties_col, users_col, wishlists_col, enquiries_col = mock_db
    app.dependency_overrides[get_properties_collection] = lambda: properties_col
    app.dependency_overrides[get_users_collection] = lambda: users_col
    app.dependency_overrides[get_wishlists_collection] = lambda: wishlists_col
    app.dependency_overrides[get_enquiries_collection] = lambda: enquiries_col
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _register_and_headers(client, email="owner1@example.com", name="Owner One", role="owner"):
    resp = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "StrongPassword123",
            "role": role,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]


def _sample_payload(**overrides):
    data = {
        "title": "Sunlit 3 BHK Apartment in Indiranagar",
        "location": "Indiranagar, Bengaluru",
        "price": 18500000,
        "property_type": "Apartment",
        "bedrooms": 3,
        "bathrooms": 3,
        "area_sqft": 1820,
        "description": "East-facing apartment with balcony, modular kitchen, and two covered parking spots.",
        "image_url": "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
    }
    data.update(overrides)
    return data


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "EstateFinder" in response.json()["name"]


def test_health_endpoint_connected(client):
    with patch("main.db_manager.verify_connection", return_value=(True, "Connected to MongoDB successfully.")):
        response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_health_endpoint_disconnected(client):
    with patch(
        "main.db_manager.verify_connection",
        return_value=(False, "Database connection is not configured."),
    ):
        response = client.get("/api/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "disconnected"


def test_auth_register_login_and_me(client):
    headers, user = _register_and_headers(client, email="priya@example.com", name="Priya Nair")
    assert user["email"] == "priya@example.com"
    assert user["role"] == "owner"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Two",
            "email": "priya@example.com",
            "password": "StrongPassword123",
            "role": "owner",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login_ok = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "StrongPassword123"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["access_token"]

    # Wrong password rejected
    login_bad = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "WrongPassword"},
    )
    assert login_bad.status_code == 401

    # /me with token works; without token fails 401
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_create_and_retrieve_property(client):
    headers, user = _register_and_headers(client)
    create_resp = client.post("/api/properties", json=_sample_payload(), headers=headers)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["id"]
    assert ObjectId.is_valid(created["id"])
    assert created["owner_id"] == user["id"]
    assert created["title"] == "Sunlit 3 BHK Apartment in Indiranagar"
    assert created["price"] == 18500000
    assert "created_at" in created

    list_resp = client.get("/api/properties")
    assert list_resp.status_code == 200
    list_body = list_resp.json()
    assert list_body["total"] == 1
    assert list_body["properties"][0]["id"] == created["id"]

    detail_resp = client.get(f"/api/properties/{created['id']}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["location"] == "Indiranagar, Bengaluru"


def test_search_and_filters(client):
    headers, _ = _register_and_headers(client)
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Cozy 2 BHK in Koregaon Park",
            location="Koregaon Park, Pune",
            price=9500000,
            property_type="Apartment",
            bedrooms=2,
            bathrooms=2,
            area_sqft=1150,
        ),
    )
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Luxury Garden Villa",
            location="Jubilee Hills, Hyderabad",
            price=42000000,
            property_type="Villa",
            bedrooms=4,
            bathrooms=4,
            area_sqft=3600,
        ),
    )
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Corner Commercial Space",
            location="BKC, Mumbai",
            price=55000000,
            property_type="Commercial",
            bedrooms=0,
            bathrooms=2,
            area_sqft=2100,
        ),
    )

    resp_search = client.get("/api/properties", params={"search": "Pune"})
    assert resp_search.status_code == 200
    assert resp_search.json()["total"] == 1
    assert resp_search.json()["properties"][0]["title"] == "Cozy 2 BHK in Koregaon Park"

    resp_type = client.get("/api/properties", params={"property_type": "Villa"})
    assert resp_type.status_code == 200
    assert resp_type.json()["total"] == 1
    assert resp_type.json()["properties"][0]["property_type"] == "Villa"

    resp_price = client.get(
        "/api/properties",
        params={"min_price": 9000000, "max_price": 20000000},
    )
    assert resp_price.status_code == 200
    assert resp_price.json()["total"] == 1

    resp_beds = client.get("/api/properties", params={"min_bedrooms": 4})
    assert resp_beds.status_code == 200
    assert resp_beds.json()["total"] == 1
    assert resp_beds.json()["properties"][0]["bedrooms"] == 4

    resp_bad_range = client.get(
        "/api/properties",
        params={"min_price": 30000000, "max_price": 10000000},
    )
    assert resp_bad_range.status_code == 400


def test_invalid_property_payload_rejected(client):
    headers, _ = _register_and_headers(client)

    assert client.post("/api/properties", headers=headers, json=_sample_payload(price=-5000)).status_code == 422
    assert client.post("/api/properties", headers=headers, json=_sample_payload(area_sqft=0)).status_code == 422
    assert client.post("/api/properties", headers=headers, json=_sample_payload(property_type="Castle")).status_code == 422
    assert (
        client.post(
            "/api/properties",
            headers=headers,
            json=_sample_payload(image_url="javascript:alert(1)"),
        ).status_code
        == 422
    )


def test_missing_and_invalid_property_ids(client):
    assert client.get("/api/properties/not-a-valid-id").status_code == 400
    missing_id = str(ObjectId())
    assert client.get(f"/api/properties/{missing_id}").status_code == 404


def test_owner_can_update_and_delete_own_listing(client):
    headers, _ = _register_and_headers(client)
    created = client.post("/api/properties", headers=headers, json=_sample_payload()).json()
    prop_id = created["id"]

    update_resp = client.put(
        f"/api/properties/{prop_id}",
        headers=headers,
        json={"price": 19200000, "title": "Updated 3 BHK Apartment in Indiranagar"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["price"] == 19200000

    delete_resp = client.delete(f"/api/properties/{prop_id}", headers=headers)
    assert delete_resp.status_code == 200
    assert delete_resp.json()["deleted_id"] == prop_id

    assert client.get(f"/api/properties/{prop_id}").status_code == 404


def test_delete_security_unauthenticated_and_invalid_and_missing(client):
    headers, _ = _register_and_headers(client)
    created = client.post("/api/properties", headers=headers, json=_sample_payload()).json()
    prop_id = created["id"]

    # Unauthenticated delete -> 401
    assert client.delete(f"/api/properties/{prop_id}").status_code == 401
    # Bad token -> 401
    assert (
        client.delete(
            f"/api/properties/{prop_id}",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code
        == 401
    )
    # Invalid ObjectId -> 400
    assert client.delete("/api/properties/not-valid-objectid", headers=headers).status_code == 400
    # Nonexistent ObjectId -> 404
    assert client.delete(f"/api/properties/{ObjectId()}", headers=headers).status_code == 404
    # Listing is still present
    assert client.get(f"/api/properties/{prop_id}").status_code == 200


def test_delete_forbidden_for_other_owner_sample_and_legacy_listings(client, mock_collection):
    owner_a_headers, owner_a = _register_and_headers(client, email="ownera@example.com", name="Owner A")
    owner_b_headers, _ = _register_and_headers(client, email="ownerb@example.com", name="Owner B")

    # Owner A creates a listing
    created_a = client.post("/api/properties", headers=owner_a_headers, json=_sample_payload()).json()
    assert created_a["owner_id"] == owner_a["id"]

    # Owner B tries to delete Owner A's listing -> 403 Forbidden
    forbidden_other = client.delete(
        f"/api/properties/{created_a['id']}",
        headers=owner_b_headers,
    )
    assert forbidden_other.status_code == 403
    assert client.get(f"/api/properties/{created_a['id']}").status_code == 200

    # Sample listing in DB -> 403 Forbidden for any ordinary owner
    sample_id = ObjectId()
    mock_collection.insert_one(
        {
            "_id": sample_id,
            "title": "Sample Protected Villa",
            "location": "Whitefield, Bengaluru",
            "price": 29500000,
            "property_type": "Villa",
            "bedrooms": 4,
            "bathrooms": 4,
            "area_sqft": 3500,
            "description": "Protected demonstration listing.",
            "image_url": "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c",
            "is_sample": True,
            "source_type": "sample",
            "listing_status": "submitted",
            "created_at": datetime.now(timezone.utc),
        }
    )
    forbidden_sample = client.delete(f"/api/properties/{sample_id}", headers=owner_a_headers)
    assert forbidden_sample.status_code == 403
    assert client.get(f"/api/properties/{sample_id}").status_code == 200

    # Legacy/original listing with no owner_id -> 403 Forbidden for ordinary owner
    legacy_id = ObjectId()
    mock_collection.insert_one(
        {
            "_id": legacy_id,
            "title": "Original Unclaimed Listing",
            "location": "Indiranagar, Bengaluru",
            "price": 15000000,
            "property_type": "Apartment",
            "bedrooms": 3,
            "bathrooms": 2,
            "area_sqft": 1600,
            "description": "Original pre-auth listing.",
            "image_url": "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
            "created_at": datetime.now(timezone.utc),
        }
    )
    forbidden_legacy = client.delete(f"/api/properties/{legacy_id}", headers=owner_a_headers)
    assert forbidden_legacy.status_code == 403
    assert client.get(f"/api/properties/{legacy_id}").status_code == 200


def test_database_failure_handling():
    def failing_collection():
        raise DatabaseUnavailableError("Database connection is not configured.")

    app.dependency_overrides[get_properties_collection] = failing_collection
    try:
        with TestClient(app) as test_client:
            resp = test_client.get("/api/properties")
            assert resp.status_code == 503
            assert "not configured" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_pymongo_runtime_failure_handling():
    class BrokenCollection:
        def find(self, *_args, **_kwargs):
            raise PyMongoError("Simulated network timeout")

    app.dependency_overrides[get_properties_collection] = lambda: BrokenCollection()
    try:
        with TestClient(app) as test_client:
            resp = test_client.get("/api/properties")
            assert resp.status_code == 503
            assert "mongodb+srv" not in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_settings_env_path_and_database_name_default(tmp_path, monkeypatch):
    """Settings always targets backend/.env and defaults DATABASE_NAME to real_estate_db."""
    assert ENV_FILE_PATH == BACKEND_DIR / ".env"

    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("DATABASE_NAME", raising=False)
    monkeypatch.delenv("MONGODB_DB_NAME", raising=False)

    monkeypatch.chdir(tmp_path)
    default_settings = Settings(_env_file=None)
    assert default_settings.database_name == "real_estate_db"
    assert default_settings.mongodb_db_name == "real_estate_db"
    assert default_settings.mongodb_uri == ""


def test_settings_loads_mongodb_uri_and_database_name_from_env_file(tmp_path, monkeypatch):
    """Settings reads MONGODB_URI and DATABASE_NAME from the explicit env file regardless of CWD."""
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("DATABASE_NAME", raising=False)
    monkeypatch.delenv("MONGODB_DB_NAME", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "MONGODB_URI=mongodb://localhost:27017/\nDATABASE_NAME=custom_estate_db\n",
        encoding="utf-8",
    )

    other_dir = tmp_path / "elsewhere"
    other_dir.mkdir()
    monkeypatch.chdir(other_dir)

    loaded = Settings(_env_file=env_file)
    assert loaded.mongodb_uri == "mongodb://localhost:27017/"
    assert loaded.database_name == "custom_estate_db"


@pytest.mark.parametrize(
    ("exc", "expected_snippet"),
    [
        (OperationFailure("bad auth"), "authentication failed"),
        (ConfigurationError("Invalid URI"), "configuration or DNS/SRV"),
        (ServerSelectionTimeoutError("timed out"), "network access denied"),
    ],
)
def test_verify_connection_sanitized_error_categories(exc, expected_snippet):
    manager = DatabaseManager()
    with patch.object(manager, "get_client", side_effect=exc):
        ok, msg = manager.verify_connection()
    assert ok is False
    assert expected_snippet in msg
    assert "mongodb+srv://" not in msg


def test_coordinates_and_verification_workflow(client, mock_collection):
    headers, _ = _register_and_headers(client, email="agent@example.com", name="Asha Rao", role="agent")

    bad_coords = client.post("/api/properties", headers=headers, json=_sample_payload(latitude=12.97))
    assert bad_coords.status_code == 422

    created_resp = client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            latitude=12.9784,
            longitude=77.6408,
            source_type="sample",
            listing_status="verified",
            is_sample=True,
            contact_name="Asha Rao",
        ),
    )
    assert created_resp.status_code == 201
    created = created_resp.json()
    assert created["latitude"] == 12.9784
    assert created["longitude"] == 77.6408
    assert created["source_type"] == "agent"
    assert created["is_sample"] is False
    assert created["listing_status"] == "pending_verification"

    legacy_id = ObjectId()
    mock_collection.insert_one(
        {
            "_id": legacy_id,
            "title": "Legacy Owner Listing",
            "location": "Mysuru",
            "price": 3200000,
            "property_type": "House",
            "bedrooms": 2,
            "bathrooms": 2,
            "area_sqft": 1000,
            "description": "Legacy document created prior to map coordinate support.",
            "image_url": "https://images.unsplash.com/photo-1570129477492-45c003edd2be",
            "created_at": datetime.now(timezone.utc),
        }
    )

    legacy_resp = client.get(f"/api/properties/{legacy_id}")
    assert legacy_resp.status_code == 200
    legacy = legacy_resp.json()
    assert legacy["latitude"] is None
    assert legacy["longitude"] is None
    assert legacy["listing_status"] == "submitted"
    assert legacy["is_sample"] is False

    pending_list = client.get("/api/properties", params={"listing_status": "pending_verification"})
    assert pending_list.status_code == 200
    assert pending_list.json()["total"] == 1


def test_geocode_endpoint(client):
    sample_geo = GeocodeResult(
        query="Indiranagar, Bengaluru",
        latitude=12.9784,
        longitude=77.6408,
        display_name="Indiranagar, Bengaluru, Karnataka, India",
        attribution="Data © OpenStreetMap contributors (ODbL)",
    )
    with patch("routes.geocode.geocode_indian_location", return_value=sample_geo):
        resp = client.get("/api/geocode", params={"q": "Indiranagar, Bengaluru"})
    assert resp.status_code == 200
    assert resp.json()["latitude"] == 12.9784

    with patch("routes.geocode.geocode_indian_location", side_effect=GeocodeNotFoundError("Not found")):
        assert client.get("/api/geocode", params={"q": "NowherePlaceXYZ"}).status_code == 404

    with patch(
        "routes.geocode.geocode_indian_location",
        side_effect=GeocodeServiceUnavailableError("Upstream error"),
    ):
        assert client.get("/api/geocode", params={"q": "Bengaluru"}).status_code == 503


def test_advanced_filters_purpose_area_and_sorting(client):
    headers, _ = _register_and_headers(client)
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Compact Rental Flat",
            location="Koramangala, Bengaluru",
            price=45000,
            listing_purpose="rent",
            area_sqft=650,
            bedrooms=1,
            bathrooms=1,
        ),
    )
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Large Villa Sale",
            location="Whitefield, Bengaluru",
            price=28000000,
            listing_purpose="sale",
            property_type="Villa",
            area_sqft=3400,
            bedrooms=4,
            bathrooms=4,
        ),
    )
    client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            title="Midsize Apartment Sale",
            location="Adyar, Chennai",
            price=8500000,
            listing_purpose="sale",
            area_sqft=1200,
            bedrooms=2,
            bathrooms=2,
        ),
    )

    rent_resp = client.get("/api/properties", params={"listing_purpose": "rent"})
    assert rent_resp.status_code == 200
    assert rent_resp.json()["total"] == 1
    assert rent_resp.json()["properties"][0]["title"] == "Compact Rental Flat"

    area_resp = client.get("/api/properties", params={"min_area": 1000, "max_area": 2000})
    assert area_resp.status_code == 200
    assert area_resp.json()["total"] == 1
    assert area_resp.json()["properties"][0]["title"] == "Midsize Apartment Sale"

    bad_area = client.get("/api/properties", params={"min_area": 2000, "max_area": 500})
    assert bad_area.status_code == 400

    price_asc = client.get("/api/properties", params={"sort_by": "price_asc"})
    assert price_asc.status_code == 200
    prices = [item["price"] for item in price_asc.json()["properties"]]
    assert prices == sorted(prices)

    area_desc = client.get("/api/properties", params={"sort_by": "area_desc"})
    assert area_desc.status_code == 200
    areas = [item["area_sqft"] for item in area_desc.json()["properties"]]
    assert areas == sorted(areas, reverse=True)


def test_wishlist_persistence_per_user(client):
    owner_a_headers, _ = _register_and_headers(client, email="wish_a@example.com")
    owner_b_headers, _ = _register_and_headers(client, email="wish_b@example.com")

    prop = client.post("/api/properties", headers=owner_a_headers, json=_sample_payload()).json()
    prop_id = prop["id"]

    # Unauthenticated wishlist calls rejected with 401
    assert client.get("/api/wishlist").status_code == 401
    assert client.post(f"/api/wishlist/{prop_id}").status_code == 401
    assert client.delete(f"/api/wishlist/{prop_id}").status_code == 401

    # Invalid / missing IDs
    assert client.post("/api/wishlist/bad-id", headers=owner_a_headers).status_code == 400
    assert client.post(f"/api/wishlist/{ObjectId()}", headers=owner_a_headers).status_code == 404

    # Save & verify persisted per user
    save_resp = client.post(f"/api/wishlist/{prop_id}", headers=owner_a_headers)
    assert save_resp.status_code == 201
    assert save_resp.json()["saved"] is True

    # User B does not see User A's saved property
    assert client.get("/api/wishlist", headers=owner_b_headers).json()["total"] == 0

    # Re-login User A and confirm favorite persists
    login_a = client.post(
        "/api/auth/login",
        json={"email": "wish_a@example.com", "password": "StrongPassword123"},
    ).json()
    fresh_headers = {"Authorization": f"Bearer {login_a['access_token']}"}
    wishlist_a = client.get("/api/wishlist", headers=fresh_headers)
    assert wishlist_a.status_code == 200
    assert wishlist_a.json()["total"] == 1
    assert wishlist_a.json()["property_ids"] == [prop_id]

    # Remove from wishlist
    del_resp = client.delete(f"/api/wishlist/{prop_id}", headers=fresh_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["saved"] is False
    assert client.get("/api/wishlist", headers=fresh_headers).json()["total"] == 0


def test_enquiries_validation_and_owner_authorization(client):
    owner_a_headers, _ = _register_and_headers(client, email="enq_a@example.com", name="Owner A")
    owner_b_headers, _ = _register_and_headers(client, email="enq_b@example.com", name="Owner B")

    prop = client.post("/api/properties", headers=owner_a_headers, json=_sample_payload()).json()
    prop_id = prop["id"]

    # Invalid enquiry inputs rejected
    bad_enq = client.post(
        f"/api/properties/{prop_id}/enquiries",
        json={
            "sender_name": "A",
            "sender_email": "not-an-email",
            "sender_phone": "12",
            "message": "short",
        },
    )
    assert bad_enq.status_code == 422

    # Valid enquiry saved
    ok_enq = client.post(
        f"/api/properties/{prop_id}/enquiries",
        json={
            "sender_name": "Kiran Patel",
            "sender_email": "kiran@example.com",
            "sender_phone": "+91 98765 43210",
            "message": "Interested in scheduling a visit this Saturday morning.",
        },
    )
    assert ok_enq.status_code == 201
    assert ok_enq.json()["property_id"] == prop_id

    # Unauthenticated read rejected with 401
    assert client.get("/api/enquiries/mine").status_code == 401
    assert client.get(f"/api/properties/{prop_id}/enquiries").status_code == 401

    # Owner A sees the enquiry; Owner B is blocked with 403 and sees 0 in /mine
    mine_a = client.get("/api/enquiries/mine", headers=owner_a_headers)
    assert mine_a.status_code == 200
    assert mine_a.json()["total"] == 1
    assert mine_a.json()["enquiries"][0]["sender_name"] == "Kiran Patel"

    prop_enq_a = client.get(f"/api/properties/{prop_id}/enquiries", headers=owner_a_headers)
    assert prop_enq_a.status_code == 200
    assert prop_enq_a.json()["total"] == 1

    assert client.get(f"/api/properties/{prop_id}/enquiries", headers=owner_b_headers).status_code == 403
    assert client.get("/api/enquiries/mine", headers=owner_b_headers).json()["total"] == 0


def test_multiple_photos_and_safe_image_upload(client, tmp_path, monkeypatch):
    import routes.uploads as uploads_route

    monkeypatch.setattr(uploads_route, "UPLOADS_DIR", tmp_path)

    headers, _ = _register_and_headers(client, email="photos@example.com")

    # Multiple photo URLs deduplicated and returned
    multi = client.post(
        "/api/properties",
        headers=headers,
        json=_sample_payload(
            image_url="https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
            image_urls=[
                "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
                "https://images.unsplash.com/photo-1600585154340-be6161a56a0c",
            ],
        ),
    )
    assert multi.status_code == 201
    assert len(multi.json()["image_urls"]) == 2

    # Unauthenticated upload -> 401
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    assert (
        client.post(
            "/api/uploads/image",
            files={"file": ("photo.png", png_bytes, "image/png")},
        ).status_code
        == 401
    )

    # Disguised non-image upload -> 400
    bad_upload = client.post(
        "/api/uploads/image",
        headers=headers,
        files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")},
    )
    assert bad_upload.status_code == 400

    # Valid PNG upload -> 201
    ok_upload = client.post(
        "/api/uploads/image",
        headers=headers,
        files={"file": ("room.png", png_bytes, "image/png")},
    )
    assert ok_upload.status_code == 201
    assert "/uploads/" in ok_upload.json()["url"]


def test_admin_verification_security_and_sample_protection(client, mock_db):
    properties_col, users_col, _, _ = mock_db

    # Public self-registration as admin must fail with 422
    self_admin = client.post(
        "/api/auth/register",
        json={
            "name": "Fake Admin",
            "email": "fakeadmin@example.com",
            "password": "StrongPassword123",
            "role": "admin",
        },
    )
    assert self_admin.status_code == 422

    owner_headers, _ = _register_and_headers(client, email="seller@example.com")
    created = client.post("/api/properties", headers=owner_headers, json=_sample_payload()).json()
    prop_id = created["id"]

    # Ordinary owner cannot verify their own listing via PUT or admin endpoint
    assert (
        client.put(
            f"/api/properties/{prop_id}",
            headers=owner_headers,
            json={"listing_status": "verified"},
        ).status_code
        == 403
    )
    assert client.get("/api/admin/listings", headers=owner_headers).status_code == 403
    assert (
        client.patch(
            f"/api/admin/listings/{prop_id}/review",
            headers=owner_headers,
            json={"decision": "verified"},
        ).status_code
        == 403
    )
    assert client.get("/api/admin/listings").status_code == 401

    # Provision authorized admin in DB and issue token
    admin_doc = {
        "name": "Site Admin",
        "email": "admin@example.com",
        "password_hash": hash_password("AdminPass123"),
        "role": UserRole.ADMIN.value,
        "created_at": datetime.now(timezone.utc),
    }
    res = users_col.insert_one(admin_doc)
    admin_doc["_id"] = res.inserted_id
    admin_token = create_access_token(serialize_user(admin_doc))
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Admin approves owner listing -> verified
    approve = client.patch(
        f"/api/admin/listings/{prop_id}/review",
        headers=admin_headers,
        json={"decision": "verified", "review_notes": "Documents checked."},
    )
    assert approve.status_code == 200
    assert approve.json()["listing_status"] == "verified"
    assert approve.json()["review_notes"] == "Documents checked."

    # Sample listing cannot be marked verified even by admin
    sample_id = ObjectId()
    properties_col.insert_one(
        {
            "_id": sample_id,
            "title": "Sample Demo Property",
            "location": "Mysuru",
            "price": 2550000,
            "property_type": "Apartment",
            "bedrooms": 1,
            "bathrooms": 1,
            "area_sqft": 600,
            "description": "Sample demo listing for display only.",
            "image_url": "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688",
            "is_sample": True,
            "source_type": "sample",
            "listing_status": "submitted",
            "created_at": datetime.now(timezone.utc),
        }
    )
    sample_review = client.patch(
        f"/api/admin/listings/{sample_id}/review",
        headers=admin_headers,
        json={"decision": "verified"},
    )
    assert sample_review.status_code == 400
