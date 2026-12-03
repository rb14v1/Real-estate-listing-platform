/**
 * REST API client for communicating with the FastAPI backend.
 * Keeps all network, auth-header, and error-parsing logic outside React components.
 */

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001"
)
  .trim()
  .replace(/\/+$/, "")
  .replace(/\/api$/i, "");

export const AUTH_TOKEN_STORAGE_KEY = "estatefinder_access_token";

export function getStoredAuthToken() {
  try {
    return localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function setStoredAuthToken(token) {
  try {
    if (token) {
      localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage unavailability
  }
}

async function parseErrorResponse(response) {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail
        .map((err) => {
          const field = Array.isArray(err.loc) ? err.loc[err.loc.length - 1] : "field";
          return `${field}: ${err.msg}`;
        })
        .join(" | ");
    }
    if (typeof data?.message === "string") {
      return data.message;
    }
  } catch {
    // Non-JSON response
  }
  return `Request failed with status ${response.status}.`;
}

async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const { token, headers: customHeaders, isFormData = false, ...fetchOptions } = options;
  const authToken = token !== undefined ? token : getStoredAuthToken();

  const headers = {
    ...(!isFormData ? { "Content-Type": "application/json" } : {}),
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    ...(customHeaders || {}),
  };

  let response;
  try {
    response = await fetch(url, {
      headers,
      ...fetchOptions,
    });
  } catch {
    throw new Error(
      "Cannot connect to the EstateFinder backend server. Please verify FastAPI is running on " +
        API_BASE_URL +
        "."
    );
  }

  if (!response.ok) {
    const message = await parseErrorResponse(response);
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return response.json();
}

// Auth
export async function registerUser(payload) {
  return request("/api/auth/register", {
    method: "POST",
    token: "",
    body: JSON.stringify(payload),
  });
}

export async function loginUser(payload) {
  return request("/api/auth/login", {
    method: "POST",
    token: "",
    body: JSON.stringify(payload),
  });
}

export async function fetchCurrentUser(token) {
  return request("/api/auth/me", { token });
}

// Health
export async function fetchHealth() {
  return request("/api/health", { token: "" });
}

// Properties
export async function fetchProperties(filters = {}) {
  const params = new URLSearchParams();

  if (filters.search?.trim()) {
    params.set("search", filters.search.trim());
  }
  if (filters.propertyType) {
    params.set("property_type", filters.propertyType);
  }
  if (filters.listingPurpose) {
    params.set("listing_purpose", filters.listingPurpose);
  }
  if (filters.listingStatus) {
    params.set("listing_status", filters.listingStatus);
  }
  if (filters.minPrice !== "" && filters.minPrice !== undefined && filters.minPrice !== null) {
    params.set("min_price", String(filters.minPrice));
  }
  if (filters.maxPrice !== "" && filters.maxPrice !== undefined && filters.maxPrice !== null) {
    params.set("max_price", String(filters.maxPrice));
  }
  if (filters.minArea !== "" && filters.minArea !== undefined && filters.minArea !== null) {
    params.set("min_area", String(filters.minArea));
  }
  if (filters.maxArea !== "" && filters.maxArea !== undefined && filters.maxArea !== null) {
    params.set("max_area", String(filters.maxArea));
  }
  if (filters.bedrooms === "4+") {
    params.set("min_bedrooms", "4");
  } else if (
    filters.bedrooms !== "" &&
    filters.bedrooms !== undefined &&
    filters.bedrooms !== null
  ) {
    params.set("bedrooms", String(filters.bedrooms));
  }
  if (filters.sortBy) {
    params.set("sort_by", filters.sortBy);
  }

  const queryString = params.toString();
  const path = queryString ? `/api/properties?${queryString}` : "/api/properties";
  return request(path, { token: "" });
}

export async function fetchPropertyById(propertyId) {
  return request(`/api/properties/${encodeURIComponent(propertyId)}`, { token: "" });
}

export async function createProperty(payload) {
  return request("/api/properties", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateProperty(propertyId, payload) {
  return request(`/api/properties/${encodeURIComponent(propertyId)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function deleteProperty(propertyId) {
  return request(`/api/properties/${encodeURIComponent(propertyId)}`, {
    method: "DELETE",
  });
}

// Wishlist
export async function fetchWishlist() {
  return request("/api/wishlist");
}

export async function addToWishlist(propertyId) {
  return request(`/api/wishlist/${encodeURIComponent(propertyId)}`, {
    method: "POST",
  });
}

export async function removeFromWishlist(propertyId) {
  return request(`/api/wishlist/${encodeURIComponent(propertyId)}`, {
    method: "DELETE",
  });
}

// Enquiries
export async function submitEnquiry(propertyId, payload) {
  return request(`/api/properties/${encodeURIComponent(propertyId)}/enquiries`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchMyEnquiries() {
  return request("/api/enquiries/mine");
}

export async function fetchPropertyEnquiries(propertyId) {
  return request(`/api/properties/${encodeURIComponent(propertyId)}/enquiries`);
}

// Uploads
export async function uploadPropertyImage(file) {
  const formData = new FormData();
  formData.append("file", file);
  return request("/api/uploads/image", {
    method: "POST",
    isFormData: true,
    body: formData,
  });
}

// Admin verification
export async function fetchAdminListings(listingStatus = "", includeSamples = false) {
  const params = new URLSearchParams();
  if (listingStatus) {
    params.set("listing_status", listingStatus);
  }
  if (includeSamples) {
    params.set("include_samples", "true");
  }
  const query = params.toString();
  return request(query ? `/api/admin/listings?${query}` : "/api/admin/listings");
}

export async function reviewAdminListing(propertyId, payload) {
  return request(`/api/admin/listings/${encodeURIComponent(propertyId)}/review`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

// Geocoding
export async function geocodeLocation(query) {
  const params = new URLSearchParams({ q: query.trim() });
  return request(`/api/geocode?${params.toString()}`, { token: "" });
}
