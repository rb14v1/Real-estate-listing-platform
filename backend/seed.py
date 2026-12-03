"""
Helper script to populate MongoDB with 10 realistic Indian sample property listings.

Uses stable deterministic ObjectIds and upserts so the script is safe to rerun
without creating duplicates or modifying/deleting existing user-created listings.

Usage (from backend/ with virtual environment active and backend/.env configured):
    python seed.py
"""

from datetime import datetime, timedelta, timezone

from bson import ObjectId

from database import db_manager
from models import PropertyCreate

SAMPLE_PROPERTIES = [
    {
        "_id": ObjectId("675000000000000000000001"),
        "title": "Cozy 1 BHK Starter Flat in Vijayanagar",
        "location": "Vijayanagar 2nd Stage, Mysuru",
        "price": 2550000,
        "property_type": "Apartment",
        "bedrooms": 1,
        "bathrooms": 1,
        "area_sqft": 600,
        "latitude": 12.3228,
        "longitude": 76.6152,
        "description": (
            "Address: 4th Cross, Vijayanagar 2nd Stage, Mysuru, Karnataka. "
            "Bright 1 BHK apartment on the 2nd floor with modular kitchenette, tiled balcony, "
            "covered two-wheeler parking, 24-hour Kaveri water supply, and easy access to Ring Road."
        ),
        "image_url": "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000002"),
        "title": "Approved Residential Plot in Sector 76",
        "location": "Sector 76, Noida",
        "price": 3800000,
        "property_type": "Plot",
        "bedrooms": 0,
        "bathrooms": 0,
        "area_sqft": 900,
        "latitude": 28.5677,
        "longitude": 77.3812,
        "description": (
            "Address: Block B, Sector 76, Noida, Uttar Pradesh. "
            "Freehold 900 sq. ft. residential plot inside a gated society near Sector 76 Metro Station. "
            "Boundary wall constructed with underground electricity and sewage lines ready."
        ),
        "image_url": "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000003"),
        "title": "2 BHK Independent House in Kothrud",
        "location": "Paud Road, Kothrud, Pune",
        "price": 5400000,
        "property_type": "House",
        "bedrooms": 2,
        "bathrooms": 2,
        "area_sqft": 1200,
        "latitude": 18.5074,
        "longitude": 73.8077,
        "description": (
            "Address: Lane 3, Ideal Colony, Kothrud, Pune, Maharashtra. "
            "Well-maintained single-story independent home with front sit-out veranda, solar water heater, "
            "granite kitchen counter, and quiet tree-lined neighborhood close to metro connectivity."
        ),
        "image_url": "https://images.unsplash.com/photo-1570129477492-45c003edd2be?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000004"),
        "title": "Sea-Breeze 2 BHK Apartment in Adyar",
        "location": "Gandhi Nagar, Adyar, Chennai",
        "price": 7850000,
        "property_type": "Apartment",
        "bedrooms": 2,
        "bathrooms": 2,
        "area_sqft": 1150,
        "latitude": 13.0068,
        "longitude": 80.2565,
        "description": (
            "Address: 2nd Main Road, Gandhi Nagar, Adyar, Chennai, Tamil Nadu. "
            "South-east facing 2 BHK flat with cross ventilation, utility balcony, covered car parking, "
            "lift access, and walking distance to Besant Nagar beach and top schools."
        ),
        "image_url": "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000005"),
        "title": "Sunlit 3 BHK Sky Apartment in Indiranagar",
        "location": "100 Feet Road, Indiranagar, Bengaluru",
        "price": 11500000,
        "property_type": "Apartment",
        "bedrooms": 3,
        "bathrooms": 3,
        "area_sqft": 1800,
        "latitude": 12.9784,
        "longitude": 77.6408,
        "description": (
            "Address: HAL 2nd Stage, Indiranagar, Bengaluru, Karnataka. "
            "Spacious 3 BHK apartment featuring floor-to-ceiling windows, modular kitchen, "
            "two covered parking bays, rooftop terrace garden, and 5-minute walk to Indiranagar Metro."
        ),
        "image_url": "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000006"),
        "title": "Renovated 3 BHK Courtyard House in Saket",
        "location": "J Block, Saket, New Delhi",
        "price": 14500000,
        "property_type": "House",
        "bedrooms": 3,
        "bathrooms": 3,
        "area_sqft": 1850,
        "latitude": 28.5245,
        "longitude": 77.2066,
        "description": (
            "Address: J-Block, Saket, New Delhi, Delhi. "
            "Freehold independent ground-and-first-floor residence with private rear courtyard, "
            "teakwood doors, rainwater harvesting, and park-facing frontage near Saket Metro."
        ),
        "image_url": "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000007"),
        "title": "Prime Corner Villa Plot on Sarjapur Road",
        "location": "Sarjapur Road, Bengaluru",
        "price": 16500000,
        "property_type": "Plot",
        "bedrooms": 0,
        "bathrooms": 0,
        "area_sqft": 2500,
        "latitude": 12.9010,
        "longitude": 77.6848,
        "description": (
            "Address: Sompura Gate, Sarjapur Road, Bengaluru, Karnataka. "
            "A-Khata corner residential plot facing a 40-foot landscaped avenue inside a gated villa "
            "community with clubhouse, underground cabling, and immediate construction approval."
        ),
        "image_url": "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000008"),
        "title": "Boutique Commercial Office Suite in Lower Parel",
        "location": "Lower Parel West, Mumbai",
        "price": 21000000,
        "property_type": "Commercial",
        "bedrooms": 0,
        "bathrooms": 2,
        "area_sqft": 1500,
        "latitude": 18.9977,
        "longitude": 72.8300,
        "description": (
            "Address: Senapati Bapat Marg, Lower Parel, Mumbai, Maharashtra. "
            "Ready-to-move Grade-A office suite with 18 workstations, glass conference room, "
            "pantry, central HVAC, and 24/7 concierge in a landmark commercial tower."
        ),
        "image_url": "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("675000000000000000000009"),
        "title": "Contemporary 4 BHK Garden Villa in Jubilee Hills",
        "location": "Road No. 45, Jubilee Hills, Hyderabad",
        "price": 24500000,
        "property_type": "Villa",
        "bedrooms": 4,
        "bathrooms": 4,
        "area_sqft": 2500,
        "latitude": 17.4326,
        "longitude": 78.4071,
        "description": (
            "Address: Road No. 45, Jubilee Hills, Hyderabad, Telangana. "
            "Gated community 4 BHK duplex villa with private lawn, double-height living area, "
            "home office room, EV charging point, and round-the-clock security."
        ),
        "image_url": "https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "_id": ObjectId("67500000000000000000000a"),
        "title": "Signature 4 BHK Waterfront Villa in Whitefield",
        "location": "Varthur Lake Road, Whitefield, Bengaluru",
        "price": 29500000,
        "property_type": "Villa",
        "bedrooms": 4,
        "bathrooms": 5,
        "area_sqft": 3500,
        "latitude": 12.9611,
        "longitude": 77.7455,
        "description": (
            "Address: Palm Meadows Enclave, Whitefield, Bengaluru, Karnataka. "
            "Expansive 3,500 sq. ft. 4 BHK luxury villa with private landscaped courtyard, "
            "Italian marble flooring, home theater lounge, servant quarters, and clubhouse access."
        ),
        "image_url": "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1200&q=80",
    },
]


def seed_database() -> None:
    """Upsert the 10 sample properties without affecting existing user-created listings."""
    connected, message = db_manager.verify_connection()
    if not connected:
        print(f"Cannot seed database: {message}")
        return

    collection = db_manager.get_properties_collection()
    base_time = datetime.now(timezone.utc)

    inserted_count = 0
    updated_count = 0

    for idx, item in enumerate(SAMPLE_PROPERTIES):
        stable_id = item["_id"]
        # Validate every sample record against the Pydantic schema used by the API
        validated = PropertyCreate(
            title=item["title"],
            location=item["location"],
            price=item["price"],
            property_type=item["property_type"],
            bedrooms=item["bedrooms"],
            bathrooms=item["bathrooms"],
            area_sqft=item["area_sqft"],
            description=item["description"],
            image_url=item["image_url"],
            latitude=item["latitude"],
            longitude=item["longitude"],
            listing_status="submitted",
            source_type="sample",
            is_sample=True,
        ).model_dump(mode="json")

        created_at = base_time - timedelta(minutes=idx * 5)

        result = collection.update_one(
            {"_id": stable_id},
            {
                "$set": validated,
                "$setOnInsert": {"created_at": created_at},
            },
            upsert=True,
        )
        if result.upserted_id is not None:
            inserted_count += 1
        elif result.matched_count > 0:
            updated_count += 1

    total_count = collection.count_documents({})
    print(
        f"Seed complete: {inserted_count} inserted, {updated_count} updated. "
        f"Total properties in collection: {total_count}."
    )
    db_manager.close()


if __name__ == "__main__":
    seed_database()
