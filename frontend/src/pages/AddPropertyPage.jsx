import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import LoadingSpinner from "../components/LoadingSpinner";
import LocationPickerMap from "../components/LocationPickerMap";
import { useAuth } from "../context/AuthContext";
import {
  createProperty,
  geocodeLocation,
  uploadPropertyImage,
} from "../services/api";
import {
  FALLBACK_PROPERTY_IMAGE,
  LISTING_PURPOSE_OPTIONS,
  PROPERTY_TYPES,
  formatINR,
} from "../utils/formatters";

const SAMPLE_IMAGE_URLS = [
  "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1200&q=80",
];

const INITIAL_FORM = {
  title: "",
  location: "",
  price: "",
  property_type: "Apartment",
  listing_purpose: "sale",
  bedrooms: "3",
  bathrooms: "2",
  area_sqft: "",
  description: "",
  source_type: "owner",
  contact_name: "",
  listing_status: "submitted",
  latitude: "",
  longitude: "",
};

/**
 * Form page for authenticated owners and agents to submit listings with multi-photo gallery & OSM coordinates.
 */
function AddPropertyPage() {
  const navigate = useNavigate();
  const { user, authLoading } = useAuth();

  const [formData, setFormData] = useState(INITIAL_FORM);
  const [imageUrls, setImageUrls] = useState([]);
  const [photoInput, setPhotoInput] = useState("");
  const [photoError, setPhotoError] = useState("");
  const [uploadingPhoto, setUploadingPhoto] = useState(false);

  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedSuccess, setSubmittedSuccess] = useState(false);

  const [geocoding, setGeocoding] = useState(false);
  const [geocodeFeedback, setGeocodeFeedback] = useState("");
  const [geocodeError, setGeocodeError] = useState("");

  useEffect(() => {
    if (user) {
      setFormData((prev) => ({
        ...prev,
        source_type: user.role === "agent" ? "agent" : "owner",
        contact_name: prev.contact_name || user.name || "",
      }));
    }
  }, [user]);

  const validateHttpUrl = (raw) => {
    try {
      const parsed = new URL(raw.trim());
      return parsed.protocol === "http:" || parsed.protocol === "https:";
    } catch {
      return false;
    }
  };

  const handleAddPhotoUrl = () => {
    const cleaned = photoInput.trim();
    if (!cleaned) {
      setPhotoError("Enter an image URL before clicking Add Photo.");
      return;
    }
    if (!validateHttpUrl(cleaned)) {
      setPhotoError("Image URL must start with http:// or https://.");
      return;
    }
    if (imageUrls.includes(cleaned)) {
      setPhotoError("That image URL is already in your photo list.");
      return;
    }
    if (imageUrls.length >= 10) {
      setPhotoError("You can attach up to 10 photos per property.");
      return;
    }

    setImageUrls((prev) => [...prev, cleaned]);
    setPhotoInput("");
    setPhotoError("");
    setErrors((prev) => ({ ...prev, images: "" }));
  };

  const handleUploadFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    if (imageUrls.length >= 10) {
      setPhotoError("You can attach up to 10 photos per property.");
      return;
    }

    setUploadingPhoto(true);
    setPhotoError("");
    try {
      const uploaded = await uploadPropertyImage(file);
      setImageUrls((prev) => [...prev, uploaded.url]);
      setErrors((prev) => ({ ...prev, images: "" }));
    } catch (err) {
      setPhotoError(err.message || "Failed to upload image file.");
    } finally {
      setUploadingPhoto(false);
    }
  };

  const handleUseSamplePhotos = () => {
    setImageUrls((prev) => {
      const merged = [...prev];
      for (const sample of SAMPLE_IMAGE_URLS) {
        if (!merged.includes(sample) && merged.length < 10) {
          merged.push(sample);
        }
      }
      return merged;
    });
    setPhotoError("");
    setErrors((prev) => ({ ...prev, images: "" }));
  };

  const handleRemovePhoto = (urlToRemove) => {
    setImageUrls((prev) => prev.filter((item) => item !== urlToRemove));
  };

  const handleMakeCoverPhoto = (index) => {
    if (index <= 0 || index >= imageUrls.length) return;
    setImageUrls((prev) => {
      const selected = prev[index];
      const rest = prev.filter((_, idx) => idx !== index);
      return [selected, ...rest];
    });
  };

  const validateForm = (resolvedImages) => {
    const nextErrors = {};

    if (!formData.title.trim() || formData.title.trim().length < 3) {
      nextErrors.title = "Title must be at least 3 characters long.";
    }
    if (!formData.location.trim() || formData.location.trim().length < 2) {
      nextErrors.location = "Please enter a valid city or locality.";
    }

    const priceNum = Number(formData.price);
    if (!formData.price || Number.isNaN(priceNum) || priceNum <= 0) {
      nextErrors.price = "Price must be a positive number greater than 0.";
    }

    const bedroomsNum = Number(formData.bedrooms);
    if (
      formData.bedrooms === "" ||
      Number.isNaN(bedroomsNum) ||
      !Number.isInteger(bedroomsNum) ||
      bedroomsNum < 0
    ) {
      nextErrors.bedrooms = "Bedrooms must be 0 or a positive whole number.";
    }

    const bathroomsNum = Number(formData.bathrooms);
    if (
      formData.bathrooms === "" ||
      Number.isNaN(bathroomsNum) ||
      !Number.isInteger(bathroomsNum) ||
      bathroomsNum < 0
    ) {
      nextErrors.bathrooms = "Bathrooms must be 0 or a positive whole number.";
    }

    const areaNum = Number(formData.area_sqft);
    if (!formData.area_sqft || Number.isNaN(areaNum) || areaNum <= 0) {
      nextErrors.area_sqft = "Area must be a positive number greater than 0.";
    }

    if (!formData.description.trim() || formData.description.trim().length < 10) {
      nextErrors.description =
        "Description must be at least 10 characters long.";
    }

    if (resolvedImages.length === 0) {
      nextErrors.images = "Add at least one valid property photo URL or upload an image.";
    }

    const hasLat = formData.latitude !== "";
    const hasLng = formData.longitude !== "";
    if (hasLat !== hasLng) {
      nextErrors.coordinates =
        "Please provide both latitude and longitude, or clear both.";
    } else if (hasLat && hasLng) {
      const latNum = Number(formData.latitude);
      const lngNum = Number(formData.longitude);
      if (Number.isNaN(latNum) || latNum < -90 || latNum > 90) {
        nextErrors.coordinates = "Latitude must be between -90 and 90.";
      } else if (Number.isNaN(lngNum) || lngNum < -180 || lngNum > 180) {
        nextErrors.coordinates = "Longitude must be between -180 and 180.";
      }
    }

    return nextErrors;
  };

  const handleChange = (event) => {
    const { name, value } = event.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
    if ((name === "latitude" || name === "longitude") && errors.coordinates) {
      setErrors((prev) => ({ ...prev, coordinates: "" }));
    }
    if (submitError) {
      setSubmitError("");
    }
  };

  const handleLookupCoordinates = async () => {
    const query = formData.location.trim();
    if (query.length < 2) {
      setGeocodeError("Enter a city or locality first before looking up coordinates.");
      return;
    }

    setGeocoding(true);
    setGeocodeError("");
    setGeocodeFeedback("");
    try {
      const result = await geocodeLocation(query);
      setFormData((prev) => ({
        ...prev,
        latitude: String(result.latitude),
        longitude: String(result.longitude),
      }));
      setErrors((prev) => ({ ...prev, coordinates: "" }));
      setGeocodeFeedback(`Matched: ${result.display_name} (${result.attribution})`);
    } catch (err) {
      setGeocodeError(
        err.message || "Could not look up coordinates. You can click the map directly."
      );
    } finally {
      setGeocoding(false);
    }
  };

  const handleMapPick = (lat, lng) => {
    setFormData((prev) => ({
      ...prev,
      latitude: String(lat),
      longitude: String(lng),
    }));
    setErrors((prev) => ({ ...prev, coordinates: "" }));
    setGeocodeError("");
    setGeocodeFeedback(`Selected pin on map: ${lat}, ${lng}`);
  };

  const handleClearCoordinates = () => {
    setFormData((prev) => ({ ...prev, latitude: "", longitude: "" }));
    setErrors((prev) => ({ ...prev, coordinates: "" }));
    setGeocodeFeedback("");
    setGeocodeError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (isSubmitting || submittedSuccess) {
      return;
    }

    // Include typed photo URL if valid and not yet clicked "Add"
    let resolvedImages = [...imageUrls];
    if (photoInput.trim()) {
      if (!validateHttpUrl(photoInput)) {
        setPhotoError("Image URL must start with http:// or https://.");
        return;
      }
      if (!resolvedImages.includes(photoInput.trim()) && resolvedImages.length < 10) {
        resolvedImages.push(photoInput.trim());
      }
    }

    const validationErrors = validateForm(resolvedImages);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setIsSubmitting(true);
    setSubmitError("");

    try {
      const payload = {
        title: formData.title.trim(),
        location: formData.location.trim(),
        price: Number(formData.price),
        property_type: formData.property_type,
        listing_purpose: formData.listing_purpose,
        bedrooms: Number(formData.bedrooms),
        bathrooms: Number(formData.bathrooms),
        area_sqft: Number(formData.area_sqft),
        description: formData.description.trim(),
        image_url: resolvedImages[0],
        image_urls: resolvedImages,
        source_type: formData.source_type,
        listing_status: formData.listing_status,
        contact_name: formData.contact_name.trim() || null,
        latitude: formData.latitude !== "" ? Number(formData.latitude) : null,
        longitude: formData.longitude !== "" ? Number(formData.longitude) : null,
      };

      const created = await createProperty(payload);
      setSubmittedSuccess(true);

      setTimeout(() => {
        navigate("/", {
          state: {
            successMessage: `Listing "${created.title}" submitted (${created.listing_status.replace("_", " ")}).`,
          },
        });
      }, 900);
    } catch (err) {
      setSubmitError(
        err.message || "Failed to save property listing. Please try again."
      );
      setIsSubmitting(false);
    }
  };

  if (authLoading) {
    return (
      <div className="container page-container">
        <LoadingSpinner message="Checking session..." />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="container page-container">
        <div className="back-row">
          <Link to="/" className="btn btn-outline btn-sm">
            &larr; Back to Listings
          </Link>
        </div>

        <div className="auth-gate-card">
          <h1 className="form-page-title">Sign In Required to Submit a Listing</h1>
          <p className="form-page-subtitle">
            Please sign in or create an Owner / Agent account before submitting
            a property so ownership, enquiries, and deletions remain protected.
          </p>
          <div className="auth-gate-actions">
            <Link
              to="/auth"
              state={{ from: "/add-property" }}
              className="btn btn-primary btn-lg"
            >
              Sign In / Create Account
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const numericPrice = Number(formData.price);
  const parsedLat =
    formData.latitude !== "" ? Number(formData.latitude) : undefined;
  const parsedLng =
    formData.longitude !== "" ? Number(formData.longitude) : undefined;

  return (
    <div className="container page-container">
      <div className="back-row">
        <Link to="/" className="btn btn-outline btn-sm">
          &larr; Back to Listings
        </Link>
      </div>

      <div className="form-page-card">
        <div className="form-page-header">
          <h1 className="form-page-title">Submit a Property Listing</h1>
          <p className="form-page-subtitle">
            Signed in as <strong>{user.name}</strong> ({user.role}). Only an
            authorized administrator can mark a listing as{" "}
            <strong>Verified</strong> after submission.
          </p>
        </div>

        {submittedSuccess && (
          <div className="alert-success" role="status">
            Property submitted successfully! Redirecting to listings...
          </div>
        )}

        {submitError && (
          <div className="status-box error-box" role="alert">
            <div className="error-icon" aria-hidden="true">
              !
            </div>
            <div className="error-content">
              <h3 className="error-title">Could not save property</h3>
              <p className="error-text">{submitError}</p>
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="property-form">
          <div className="form-grid-2">
            <div className="form-field form-span-2">
              <label htmlFor="prop-title" className="field-label">
                Property Title *
              </label>
              <input
                id="prop-title"
                name="title"
                type="text"
                className={`field-input ${errors.title ? "field-input--error" : ""}`}
                placeholder="e.g., Spacious 3 BHK Apartment in Indiranagar"
                value={formData.title}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.title && <span className="field-error">{errors.title}</span>}
            </div>

            <div className="form-field">
              <label htmlFor="prop-purpose" className="field-label">
                Listing Purpose *
              </label>
              <select
                id="prop-purpose"
                name="listing_purpose"
                className="field-input"
                value={formData.listing_purpose}
                onChange={handleChange}
                disabled={isSubmitting}
              >
                {LISTING_PURPOSE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="prop-type" className="field-label">
                Property Type *
              </label>
              <select
                id="prop-type"
                name="property_type"
                className="field-input"
                value={formData.property_type}
                onChange={handleChange}
                disabled={isSubmitting}
              >
                {PROPERTY_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="prop-location" className="field-label">
                Location (Locality, City) *
              </label>
              <input
                id="prop-location"
                name="location"
                type="text"
                className={`field-input ${errors.location ? "field-input--error" : ""}`}
                placeholder="e.g., Indiranagar, Bengaluru"
                value={formData.location}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.location && (
                <span className="field-error">{errors.location}</span>
              )}
            </div>

            <div className="form-field">
              <label htmlFor="prop-contact" className="field-label">
                Contact Display Name
              </label>
              <input
                id="prop-contact"
                name="contact_name"
                type="text"
                className="field-input"
                placeholder="e.g., Rohan Mehta"
                value={formData.contact_name}
                onChange={handleChange}
                disabled={isSubmitting}
              />
            </div>

            <div className="form-field">
              <label htmlFor="prop-price" className="field-label">
                Price in INR (₹) {formData.listing_purpose === "rent" ? "per month " : ""}*
              </label>
              <input
                id="prop-price"
                name="price"
                type="number"
                min="1"
                step="1000"
                className={`field-input ${errors.price ? "field-input--error" : ""}`}
                placeholder="e.g., 12500000"
                value={formData.price}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {numericPrice > 0 && (
                <span className="field-hint">
                  Formatted preview: {formatINR(numericPrice)}
                </span>
              )}
              {errors.price && <span className="field-error">{errors.price}</span>}
            </div>

            <div className="form-field">
              <label htmlFor="prop-area" className="field-label">
                Area (sq. ft.) *
              </label>
              <input
                id="prop-area"
                name="area_sqft"
                type="number"
                min="1"
                className={`field-input ${errors.area_sqft ? "field-input--error" : ""}`}
                placeholder="e.g., 1650"
                value={formData.area_sqft}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.area_sqft && (
                <span className="field-error">{errors.area_sqft}</span>
              )}
            </div>

            <div className="form-field">
              <label htmlFor="prop-bedrooms" className="field-label">
                Bedrooms *
              </label>
              <input
                id="prop-bedrooms"
                name="bedrooms"
                type="number"
                min="0"
                max="50"
                className={`field-input ${errors.bedrooms ? "field-input--error" : ""}`}
                value={formData.bedrooms}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.bedrooms && (
                <span className="field-error">{errors.bedrooms}</span>
              )}
            </div>

            <div className="form-field">
              <label htmlFor="prop-bathrooms" className="field-label">
                Bathrooms *
              </label>
              <input
                id="prop-bathrooms"
                name="bathrooms"
                type="number"
                min="0"
                max="50"
                className={`field-input ${errors.bathrooms ? "field-input--error" : ""}`}
                value={formData.bathrooms}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.bathrooms && (
                <span className="field-error">{errors.bathrooms}</span>
              )}
            </div>

            <div className="form-field form-span-2">
              <label htmlFor="prop-status" className="field-label">
                Submission Stage
              </label>
              <select
                id="prop-status"
                name="listing_status"
                className="field-input"
                value={formData.listing_status}
                onChange={handleChange}
                disabled={isSubmitting}
              >
                <option value="submitted">Submitted (Initial Entry)</option>
                <option value="pending_verification">
                  Pending Verification (Submit for Admin Review)
                </option>
              </select>
            </div>

            {/* Multiple Property Photos Section */}
            <div className="form-field form-span-2">
              <div className="label-row">
                <label htmlFor="prop-photo-url" className="field-label">
                  Property Photos (Add URLs or Upload JPEG/PNG/WEBP, up to 10) *
                </label>
                <button
                  type="button"
                  className="btn-link"
                  onClick={handleUseSamplePhotos}
                  disabled={isSubmitting}
                >
                  Add sample photos
                </button>
              </div>

              <div className="photo-input-row">
                <input
                  id="prop-photo-url"
                  type="url"
                  className={`field-input ${errors.images ? "field-input--error" : ""}`}
                  placeholder="https://images.unsplash.com/..."
                  value={photoInput}
                  onChange={(e) => {
                    setPhotoInput(e.target.value);
                    if (photoError) setPhotoError("");
                  }}
                  disabled={isSubmitting}
                />
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={handleAddPhotoUrl}
                  disabled={isSubmitting}
                >
                  Add Photo URL
                </button>
                <label className="btn btn-outline btn-sm upload-file-label">
                  {uploadingPhoto ? "Uploading..." : "Upload File"}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleUploadFile}
                    disabled={isSubmitting || uploadingPhoto}
                    hidden
                  />
                </label>
              </div>

              {photoError && <span className="field-error">{photoError}</span>}
              {errors.images && <span className="field-error">{errors.images}</span>}

              {imageUrls.length > 0 && (
                <div className="photo-thumb-grid">
                  {imageUrls.map((url, idx) => (
                    <div key={url} className="photo-thumb-card">
                      <img
                        src={url}
                        alt={`Property photo ${idx + 1}`}
                        className="photo-thumb-img"
                        onError={(e) => {
                          e.currentTarget.src = FALLBACK_PROPERTY_IMAGE;
                        }}
                      />
                      <div className="photo-thumb-actions">
                        {idx === 0 ? (
                          <span className="cover-badge">Cover Photo</span>
                        ) : (
                          <button
                            type="button"
                            className="btn-link"
                            onClick={() => handleMakeCoverPhoto(idx)}
                          >
                            Set Cover
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn-link photo-remove-btn"
                          onClick={() => handleRemovePhoto(url)}
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Free OpenStreetMap Coordinate Picker */}
            <div className="form-field form-span-2">
              <div className="label-row">
                <span className="field-label">
                  Map Coordinates (Optional — Free OpenStreetMap)
                </span>
                <div className="coord-buttons">
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={handleLookupCoordinates}
                    disabled={isSubmitting || geocoding}
                  >
                    {geocoding ? "Looking up..." : "Find Coordinates from Location"}
                  </button>
                  {(formData.latitude !== "" || formData.longitude !== "") && (
                    <button
                      type="button"
                      className="btn-link"
                      onClick={handleClearCoordinates}
                      disabled={isSubmitting}
                    >
                      Clear Pin
                    </button>
                  )}
                </div>
              </div>

              <div className="form-grid-2">
                <input
                  id="prop-lat"
                  name="latitude"
                  type="number"
                  step="0.000001"
                  className="field-input"
                  placeholder="Latitude (e.g., 12.9784)"
                  value={formData.latitude}
                  onChange={handleChange}
                  disabled={isSubmitting}
                  aria-label="Latitude"
                />
                <input
                  id="prop-lng"
                  name="longitude"
                  type="number"
                  step="0.000001"
                  className="field-input"
                  placeholder="Longitude (e.g., 77.6408)"
                  value={formData.longitude}
                  onChange={handleChange}
                  disabled={isSubmitting}
                  aria-label="Longitude"
                />
              </div>

              {errors.coordinates && (
                <span className="field-error">{errors.coordinates}</span>
              )}
              {geocodeFeedback && (
                <span className="field-hint">{geocodeFeedback}</span>
              )}
              {geocodeError && (
                <span className="field-error">{geocodeError}</span>
              )}

              <LocationPickerMap
                latitude={parsedLat}
                longitude={parsedLng}
                onPick={handleMapPick}
              />
              <span className="picker-help-text">
                Click anywhere on the map to set coordinates, or leave blank.
                Geocoding uses OpenStreetMap Nominatim (Data &copy; OpenStreetMap
                contributors).
              </span>
            </div>

            <div className="form-field form-span-2">
              <label htmlFor="prop-description" className="field-label">
                Description *
              </label>
              <textarea
                id="prop-description"
                name="description"
                rows="4"
                className={`field-input ${errors.description ? "field-input--error" : ""}`}
                placeholder="Include full address/landmark, neighborhood amenities, parking, facing, etc."
                value={formData.description}
                onChange={handleChange}
                disabled={isSubmitting}
                required
              />
              {errors.description && (
                <span className="field-error">{errors.description}</span>
              )}
            </div>
          </div>

          <div className="form-actions">
            <Link to="/" className="btn btn-outline">
              Cancel
            </Link>
            <button
              type="submit"
              className="btn btn-primary btn-lg"
              disabled={isSubmitting || submittedSuccess}
            >
              {isSubmitting ? "Submitting Listing..." : "Submit Listing"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AddPropertyPage;
