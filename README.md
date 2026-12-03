# EstateFinder — Real Estate Listing Platform

*(Repository: Real-estate-listing-platform)*

A full-stack **Real Estate Listing Platform** built with **React (Vite + JavaScript)**, **Python (FastAPI)**, and **MongoDB (PyMongo)**.

> **Important Security Notice (Learning & Portfolio Project):**
> This initial version does not include user authentication or role-based authorization. Do **not** deploy the `POST`, `PUT`, or `DELETE` property-management APIs to a public production environment without adding authentication (such as JWT/OAuth2) and ownership/admin authorization checks.

---

## Features

- **Dynamic Property Listings:** Fetches listings stored in MongoDB via FastAPI REST APIs with Indian Rupee (`₹`) formatting (`en-IN` grouping + Cr/Lakh helper labels).
- **Free Interactive Map (Leaflet + OpenStreetMap):** List/Map toggle synchronized with search and filters, custom markers with popup previews, automatic bounds fitting, and graceful handling for listings without coordinates.
- **Free On-Demand Geocoding (OpenStreetMap Nominatim):** Optional coordinate lookup (`GET /api/geocode`) with a 1 req/sec rate limiter, in-memory cache, and interactive map-click picker on the submission form (zero Google Maps API keys or billing required).
- **Owner & Agent Listing Workflow:** Distinguishes `Sample Demo` listings from `Owner`/`Agent` submissions and tracks `Submitted`, `Pending Verification`, and `Verified` statuses.
- **Search & Multi-Criteria Filtering:** Search by title or location, filter by property type (`Apartment`, `House`, `Villa`, `Plot`, `Commercial`), price range (`min_price` / `max_price`), bedrooms, and verification status, plus a one-click **Clear All Filters** button.
- **Dedicated Property Details Page:** Displays high-resolution photo (with automatic offline SVG fallback), full specifications, listed date, enquiry form preview, and listing deletion with confirmation.
- **Add Property Workflow:** Validated form with real-time `₹` formatting preview, image URL preview, duplicate-submission prevention, and MongoDB persistence.
- **FastAPI Backend & Validation:** Strict Pydantic v2 validation, safe regex-escaped search queries, ObjectId validation, CORS restrictions, and graceful `503` error handling when MongoDB is unavailable.

---

## Project Structure

```text
real-estate-platform/
├── .gitignore
├── README.md
├── backend/
│   ├── .env.example
│   ├── .gitignore
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── requirements.txt
│   ├── seed.py
│   ├── routes/
│   │   ├── __init__.py
│   │   └── properties.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── property_service.py
│   └── tests/
│       ├── __init__.py
│       └── test_properties.py
└── frontend/
    ├── .env.example
    ├── .gitignore
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── assets/
        │   └── logo.svg
        ├── components/
        │   ├── ErrorMessage.jsx
        │   ├── Footer.jsx
        │   ├── LoadingSpinner.jsx
        │   ├── Navbar.jsx
        │   ├── PropertyCard.jsx
        │   └── SearchBar.jsx
        ├── pages/
        │   ├── AddPropertyPage.jsx
        │   ├── HomePage.jsx
        │   └── PropertyDetailsPage.jsx
        ├── services/
        │   └── api.js
        ├── utils/
        │   └── formatters.js
        ├── App.css
        ├── App.jsx
        ├── index.css
        └── main.jsx
```

---

## Prerequisites (Windows)

1. **Python:** Python `3.11+` (tested on Python `3.14.7`).
2. **Node.js & npm:** Node.js `18+` LTS or newer (tested on Node `v24.21.0` and npm `11.19.0`).
3. **MongoDB Atlas account** (free M0 tier) or **MongoDB Community Server** installed locally.

Verify versions in Windows PowerShell:

```powershell
python --version
node --version
npm --version
```

---

## Windows PowerShell Setup Guide

### 1. Create and Activate the Python Virtual Environment

Open a PowerShell terminal in the project root (`real-estate-platform`):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> If PowerShell blocks script activation, run:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### 2. Install Backend Dependencies

With `(.venv)` active inside `backend\`:

```powershell
pip install -r requirements.txt
```

### 3. Install Frontend Dependencies

Open a **second** PowerShell terminal (or navigate to `frontend\`):

```powershell
cd frontend
npm install
```

### 4. Configure MongoDB Atlas (Recommended Default)

1. Sign in to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) and create a free **M0** cluster.
2. Go to **Database Access** → **Add New Database User** → choose Password authentication and save your username and password.
3. Go to **Network Access** → **Add IP Address** → click **Add Current IP Address** (or `0.0.0.0/0` temporarily for testing).
4. Go to **Database** → click **Connect** → **Drivers** → select **Python** and copy your connection string:
   ```text
   mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority
   ```
5. Replace `<username>`, `<password>`, and `<cluster-url>` with your actual credentials (if your password contains special characters like `@` or `#`, URL-encode them).

> **Local Alternative:** If you prefer local MongoDB Community Server, use `MONGODB_URI=mongodb://localhost:27017/`.

### 5. Create `.env` Files from `.env.example`

In `backend\`:

```powershell
Copy-Item .env.example .env
```

Edit `backend\.env` and set your `MONGODB_URI`:

```env
MONGODB_URI=mongodb+srv://your_user:your_password@your_cluster.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=real_estate_db
MONGODB_COLLECTION_NAME=properties
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

In `frontend\`:

```powershell
Copy-Item .env.example .env
```

*(Never commit `.env` files to Git; both are listed in `.gitignore`.)*

### 6. (Optional) Seed Sample Properties

Once `backend\.env` is configured and connected to MongoDB, you can populate 6 sample Indian properties:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python seed.py
```

---

## Running the Application Locally

Run the backend and frontend in **two separate PowerShell terminals**.

### Terminal 1 — Start FastAPI Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 2 — Start React Frontend

```powershell
cd frontend
npm run dev
```

### Local URLs

- **Frontend Web App:** http://localhost:5173
- **FastAPI Root:** http://localhost:8000
- **Health Check:** http://localhost:8000/api/health
- **Swagger API Docs:** http://localhost:8000/docs

---

## Running Tests & Build Checks

### Backend Tests (pytest)

Tests use an isolated in-memory `mongomock` collection so your live MongoDB data is never touched:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v
```

### Frontend Production Build

```powershell
cd frontend
npm run build
```

---

## API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API welcome message |
| `GET` | `/api/health` | Backend and MongoDB connection status |
| `GET` | `/api/properties` | List properties with optional `search`, `property_type`, `min_price`, `max_price`, `bedrooms`, `min_bedrooms` |
| `GET` | `/api/properties/{property_id}` | Get single property by MongoDB ObjectId |
| `POST` | `/api/properties` | Create a validated property listing |
| `PUT` | `/api/properties/{property_id}` | Update a property listing |
| `DELETE` | `/api/properties/{property_id}` | Delete a property listing |

---

## Troubleshooting Common Windows Errors

1. **PowerShell says `Activate.ps1 cannot be loaded because running scripts is disabled`:**
   Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once in PowerShell, then retry `.\.venv\Scripts\Activate.ps1`.
2. **`/api/health` returns `503` or `Database connection is not configured`:**
   Ensure `backend\.env` exists and `MONGODB_URI` no longer contains `<username>`, `<password>`, or `<cluster-url>` placeholders.
3. **Atlas connection timeout (`Unable to reach MongoDB server`):**
   Check **Network Access** in MongoDB Atlas to ensure your current IP address is allowlisted and outbound port `27017` / SRV DNS is not blocked by a firewall/VPN.
4. **Frontend shows `Cannot connect to the EstateFinder backend server`:**
   Verify Terminal 1 is running `uvicorn main:app --reload --host 127.0.0.1 --port 8000` and `frontend\.env` points to `http://localhost:8000`.
5. **CORS error in browser console:**
   Make sure `CORS_ORIGINS` in `backend\.env` matches the exact browser origin (`http://localhost:5173`).
