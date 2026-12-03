import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  FALLBACK_PROPERTY_IMAGE,
  formatArea,
  formatCompactINR,
  formatINR,
  getPropertyImages,
  getStatusMeta,
  hasValidCoordinates,
} from "../utils/formatters";

/**
 * Property listing card with wishlist heart toggle, status/purpose badges, and map indicator.
 */
function PropertyCard({ property, onWishlistChange }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { isSaved, toggleWishlist, wishlistBusyIds } = useAuth();

  const images = getPropertyImages(property);
  const [imageSrc, setImageSrc] = useState(images[0] || FALLBACK_PROPERTY_IMAGE);

  const statusMeta = getStatusMeta(property);
  const pinnedOnMap = hasValidCoordinates(property);
  const saved = isSaved(property.id);
  const busy = wishlistBusyIds.has(property.id);

  const handleImageError = () => {
    if (imageSrc !== FALLBACK_PROPERTY_IMAGE) {
      setImageSrc(FALLBACK_PROPERTY_IMAGE);
    }
  };

  const handleHeartClick = async (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (busy) return;

    try {
      const nextSaved = await toggleWishlist(property.id);
      if (onWishlistChange) {
        onWishlistChange(property.id, nextSaved);
      }
    } catch (err) {
      if (err.requiresAuth) {
        navigate("/auth", { state: { from: location.pathname } });
      }
    }
  };

  return (
    <article className="property-card">
      <Link to={`/properties/${property.id}`} className="property-card-link">
        <div className="property-image-wrap">
          <img
            src={imageSrc}
            alt={property.title}
            className="property-image"
            loading="lazy"
            onError={handleImageError}
          />
          <span className="property-badge">
            {property.property_type} &bull; {statusMeta.purposeLabel}
          </span>

          <button
            type="button"
            className={`wishlist-heart-btn ${saved ? "wishlist-heart-btn--saved" : ""}`}
            onClick={handleHeartClick}
            disabled={busy}
            aria-label={saved ? "Remove from saved properties" : "Save property to wishlist"}
            aria-pressed={saved}
            title={saved ? "Saved to wishlist" : "Save property"}
          >
            {saved ? "\u2665" : "\u2661"}
          </button>

          {images.length > 1 && (
            <span className="property-photo-count">
              {images.length} photos
            </span>
          )}
          {pinnedOnMap && (
            <span className="property-map-badge" title="Coordinates available for Map view">
              Map Pin
            </span>
          )}
        </div>

        <div className="property-card-body">
          <div className="property-status-row">
            <span className={`status-pill ${statusMeta.className}`}>
              {statusMeta.label}
            </span>
            <span className="source-pill">{statusMeta.sourceLabel}</span>
          </div>

          <div className="property-price-row">
            <span className="property-price">
              {formatINR(property.price)}
              {property.listing_purpose === "rent" ? "/mo" : ""}
            </span>
            <span className="property-price-compact">
              {formatCompactINR(property.price)}
            </span>
          </div>

          <h3 className="property-title">{property.title}</h3>

          <p className="property-location">
            <span aria-hidden="true">&#128205;</span> {property.location}
          </p>

          <div className="property-meta" aria-label="Property specifications">
            <span className="meta-item">
              <strong>{property.bedrooms}</strong>{" "}
              {property.bedrooms === 1 ? "Bed" : "Beds"}
            </span>
            <span className="meta-divider" aria-hidden="true">
              &bull;
            </span>
            <span className="meta-item">
              <strong>{property.bathrooms}</strong>{" "}
              {property.bathrooms === 1 ? "Bath" : "Baths"}
            </span>
            <span className="meta-divider" aria-hidden="true">
              &bull;
            </span>
            <span className="meta-item">{formatArea(property.area_sqft)}</span>
          </div>
        </div>
      </Link>
    </article>
  );
}

export default PropertyCard;
