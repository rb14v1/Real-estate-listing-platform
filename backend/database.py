"""MongoDB connection management and health verification using PyMongo."""

import logging
from typing import Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import (
    ConfigurationError,
    ConnectionFailure,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)

from config import get_settings

logger = logging.getLogger(__name__)


class DatabaseUnavailableError(Exception):
    """Raised when the MongoDB database is not configured or unreachable."""


class DatabaseManager:
    """Manages a shared PyMongo client, database handle, and indexes."""

    def __init__(self) -> None:
        self._client: Optional[MongoClient] = None
        self._client_uri: Optional[str] = None
        self._indexes_created: bool = False

    def _is_placeholder_uri(self, uri: str) -> bool:
        """Detect unconfigured or placeholder MongoDB connection strings."""
        cleaned = uri.strip()
        if not cleaned:
            return True
        placeholders = ("<username>", "<password>", "<db_password>", "<cluster-url>")
        return any(token in cleaned for token in placeholders)

    def get_client(self) -> MongoClient:
        """Create or return the PyMongo client."""
        settings = get_settings()
        if self._is_placeholder_uri(settings.mongodb_uri):
            raise DatabaseUnavailableError(
                "Database connection is not configured. Please set MONGODB_URI in backend/.env."
            )

        if self._client is not None and self._client_uri != settings.mongodb_uri:
            self.close()

        if self._client is None:
            self._client = MongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=10000,
            )
            self._client_uri = settings.mongodb_uri
        return self._client

    def get_database(self) -> Database:
        """Return the configured MongoDB database instance."""
        settings = get_settings()
        client = self.get_client()
        return client[settings.database_name]

    def get_properties_collection(self) -> Collection:
        """Return the configured properties collection."""
        settings = get_settings()
        database = self.get_database()
        return database[settings.mongodb_collection_name]

    def get_users_collection(self) -> Collection:
        """Return the configured users collection."""
        settings = get_settings()
        database = self.get_database()
        return database[settings.users_collection_name]

    def get_wishlists_collection(self) -> Collection:
        """Return the configured wishlists collection."""
        settings = get_settings()
        database = self.get_database()
        return database[settings.wishlists_collection_name]

    def get_enquiries_collection(self) -> Collection:
        """Return the configured enquiries collection."""
        settings = get_settings()
        database = self.get_database()
        return database[settings.enquiries_collection_name]

    def ensure_indexes(self) -> None:
        """Create indexes that accelerate common property, wishlist, enquiry, and user queries."""
        if self._indexes_created:
            return

        collection = self.get_properties_collection()
        collection.create_index([("created_at", DESCENDING)], name="idx_created_at_desc")
        collection.create_index([("property_type", ASCENDING)], name="idx_property_type")
        collection.create_index([("listing_purpose", ASCENDING)], name="idx_listing_purpose")
        collection.create_index([("price", ASCENDING)], name="idx_price")
        collection.create_index([("area_sqft", ASCENDING)], name="idx_area_sqft")
        collection.create_index([("bedrooms", ASCENDING)], name="idx_bedrooms")
        collection.create_index([("location", ASCENDING)], name="idx_location")
        collection.create_index([("owner_id", ASCENDING)], name="idx_owner_id")

        users_collection = self.get_users_collection()
        users_collection.create_index([("email", ASCENDING)], unique=True, name="idx_user_email_unique")

        wishlists_collection = self.get_wishlists_collection()
        wishlists_collection.create_index(
            [("user_id", ASCENDING), ("property_id", ASCENDING)],
            unique=True,
            name="idx_wishlist_user_property_unique",
        )

        enquiries_collection = self.get_enquiries_collection()
        enquiries_collection.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_enquiry_owner_created")
        enquiries_collection.create_index([("property_id", ASCENDING), ("created_at", DESCENDING)], name="idx_enquiry_property_created")
        self._indexes_created = True

    def verify_connection(self) -> tuple[bool, str]:
        """
        Ping MongoDB to verify connectivity.

        Returns a tuple of (is_connected, human_readable_message) without exposing credentials.
        """
        try:
            client = self.get_client()
            client.admin.command("ping")
            self.ensure_indexes()
            return True, "Connected to MongoDB successfully."
        except DatabaseUnavailableError as exc:
            return False, str(exc)
        except OperationFailure as exc:
            logger.warning("MongoDB authentication/operation failed: %s", type(exc).__name__)
            return (
                False,
                "MongoDB authentication failed. Verify username, password (without < > brackets), and database user permissions.",
            )
        except ConfigurationError as exc:
            logger.warning("MongoDB configuration/DNS check failed: %s", type(exc).__name__)
            return (
                False,
                "MongoDB URI configuration or DNS/SRV resolution failed. Check MONGODB_URI format and DNS settings.",
            )
        except (ServerSelectionTimeoutError, ConnectionFailure) as exc:
            logger.warning("MongoDB network/TLS check failed: %s", type(exc).__name__)
            return (
                False,
                "Unable to reach MongoDB Atlas (network access denied, IP not allowlisted, or TLS/network timeout).",
            )
        except PyMongoError as exc:
            logger.warning("MongoDB connectivity check failed: %s", type(exc).__name__)
            return False, "Unable to reach MongoDB server. Check MONGODB_URI and network access."

    def close(self) -> None:
        """Close the PyMongo client on application shutdown."""
        if self._client is not None:
            self._client.close()
            self._client = None
            self._client_uri = None
            self._indexes_created = False


db_manager = DatabaseManager()


def get_properties_collection() -> Collection:
    """FastAPI dependency that yields the properties MongoDB collection."""
    return db_manager.get_properties_collection()


def get_users_collection() -> Collection:
    """FastAPI dependency that yields the users MongoDB collection."""
    return db_manager.get_users_collection()


def get_wishlists_collection() -> Collection:
    """FastAPI dependency that yields the wishlists MongoDB collection."""
    return db_manager.get_wishlists_collection()


def get_enquiries_collection() -> Collection:
    """FastAPI dependency that yields the enquiries MongoDB collection."""
    return db_manager.get_enquiries_collection()
