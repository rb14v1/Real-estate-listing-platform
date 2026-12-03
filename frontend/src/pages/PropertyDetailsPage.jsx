import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";
import PropertyMap from "../components/PropertyMap";
import { useAuth } from "../context/AuthContext";
import {
  deleteProperty,
  fetchPropertyById,
  fetchPropertyEnquiries,
  submitEnquiry,
  updateProperty,
} from "../services/api";
import {
  FALLBACK_PROPERTY_IMAGE,
  LISTING_STATUS_OPTIONS,
  formatArea,
  formatCompactINR,
  formatDate,
  formatINR,
  getPropertyImages,
  getStatusMeta,
  hasValidCoordinates,
} from "../utils/formatters";

/**
 * Property details page with multi-photo gallery, wishlist heart, persistent enquiries, and secure delete.
 */
function PropertyDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, isSaved, toggleWishlist, wishlistBusyIds } = useAuth();

  const [property, setProperty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedPhotoIndex, setSelectedPhotoIndex] = useState(0);
  const [brokenPhotoUrls, setBrokenPhotoUrls] = useState(() => new Set());

  // Verification status review state
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [statusError, setStatusError] = useState("");

  // Persistent MongoDB enquiry form state
  const [showEnquiry, setShowEnquiry] = useState(false);
  const [enquiryForm, setEnquiryForm] = useState({
    sender_name: "",
    sender_email: "",
    sender_phone: "",
    message: "",
  });
  const [enquirySubmitting, setEnquirySubmitting] = useState(false);
  const [enquirySent, setEnquirySent] = useState(false);
  const [enquiryError, setEnquiryError] = useState("");

  // Owner-only enquiries list for this property
  const [propertyEnquiries, setPropertyEnquiries] = useState([]);
  const [loadingEnquiries, setLoadingEnquiries] = useState(false);

  // Delete confirmation modal state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  const loadProperty = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchPropertyById(id);
      setProperty(data);
      setSelectedPhotoIndex(0);
      setBrokenPhotoUrls(new Set());
      setEnquiryForm((prev) => ({
        sender_name: prev.sender_name || user?.name || "",
        sender_email: prev.sender_email || user?.email || "",
        sender_phone: prev.sender_phone || "",
        message: `Hi, I am interested in "${data.title}" (${data.location}). Please share more details.`,
      }));
    } catch (err) {
      setError(err.message || "Unable to load property details.");
    } finally {
      setLoading(false);
    }
  }, [id, user]);

  useEffect(() => {
    loadProperty();
  }, [loadProperty]);

  const isOwner = Boolean(
    user &&
      property &&
      !property.is_sample &&
      property.owner_id &&
      property.owner_id === user.id
  );
  const isAdmin = Boolean(user && user.role === "admin");
  const canManage = isOwner || isAdmin;

  useEffect(() => {
    if (!property || !canManage) {
      setPropertyEnquiries([]);
      return;
    }

    let active = true;
    setLoadingEnquiries(true);
    fetchPropertyEnquiries(property.id)
      .then((res) => {
        if (active) setPropertyEnquiries(res.enquiries || []);
      })
      .catch(() => {
        if (active) setPropertyEnquiries([]);
      })
      .finally(() => {
        if (active) setLoadingEnquiries(false);
      });

    return () => {
      active = false;
    };
  }, [canManage, property]);

  const handleStatusChange = async (nextStatus) => {
    if (!property || nextStatus === property.listing_status) return;
    setUpdatingStatus(true);
    setStatusMessage("");
    setStatusError("");
    try {
      const updated = await updateProperty(property.id, {
        listing_status: nextStatus,
      });
      setProperty(updated);
      setStatusMessage("Listing status updated.");
    } catch (err) {
      setStatusError(err.message || "Failed to update listing status.");
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleWishlistClick = async () => {
    if (!property) return;
    try {
      await toggleWishlist(property.id);
    } catch (err) {
      if (err.requiresAuth) {
        navigate("/auth", { state: { from: location.pathname } });
      }
    }
  };

  const handleEnquirySubmit = async (event) => {
    event.preventDefault();
    if (enquirySubmitting) return;

    if (
      !enquiryForm.sender_name.trim() ||
      !enquiryForm.sender_email.trim() ||
      !enquiryForm.sender_phone.trim() ||
      enquiryForm.message.trim().length < 10
    ) {
      setEnquiryError(
        "Please fill in your name, valid email, phone number, and a message (at least 10 characters)."
      );
      return;
    }

    setEnquirySubmitting(true);
    setEnquiryError("");
    try {
      const created = await submitEnquiry(property.id, {
        sender_name: enquiryForm.sender_name.trim(),
        sender_email: enquiryForm.sender_email.trim(),
        sender_phone: enquiryForm.sender_phone.trim(),
        message: enquiryForm.message.trim(),
      });
      setEnquirySent(true);
      if (canManage) {
        setPropertyEnquiries((prev) => [created, ...prev]);
      }
    } catch (err) {
      setEnquiryError(err.message || "Failed to submit enquiry. Please check your details.");
    } finally {
      setEnquirySubmitting(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!property || isDeleting) return;

    setIsDeleting(true);
    setDeleteError("");
    try {
      await deleteProperty(property.id);
      setShowDeleteModal(false);
      navigate("/", {
        state: {
          successMessage: `Listing "${property.title}" has been deleted successfully.`,
        },
      });
    } catch (err) {
      const message =
        err.status === 404
          ? "This listing has already been deleted or no longer exists."
          : err.message || "Failed to delete property listing.";
      setDeleteError(message);
      setShowDeleteModal(false);
      setIsDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="container page-container">
        <LoadingSpinner message="Loading property details..." />
      </div>
    );
  }

  if (error || !property) {
    return (
      <div className="container page-container">
        <div className="back-row">
          <Link to="/" className="btn btn-outline btn-sm">
            &larr; Back to Listings
          </Link>
        </div>
        <ErrorMessage
          title="Property not available"
          message={error || "The requested property could not be found."}
          onRetry={loadProperty}
        />
      </div>
    );
  }

  const statusMeta = getStatusMeta(property);
  const pinnedOnMap = hasValidCoordinates(property);
  const galleryImages = getPropertyImages(property);
  const activeUrl = galleryImages[selectedPhotoIndex] || FALLBACK_PROPERTY_IMAGE;
  const displaySrc = brokenPhotoUrls.has(activeUrl)
    ? FALLBACK_PROPERTY_IMAGE
    : activeUrl;

  const saved = isSaved(property.id);
  const wishlistBusy = wishlistBusyIds.has(property.id);

  const allowedStatusOptions = isAdmin
    ? LISTING_STATUS_OPTIONS
    : LISTING_STATUS_OPTIONS.filter(
        (opt) => opt.value !== "verified" && opt.value !== "rejected"
      );

  return (
    <div className="container page-container">
      <div className="details-top-bar">
        <Link to="/" className="btn btn-outline btn-sm">
          &larr; Back to Listings
        </Link>

        <div className="details-top-actions">
          <button
            type="button"
            className={`btn btn-sm ${saved ? "btn-primary" : "btn-outline"}`}
            onClick={handleWishlistClick}
            disabled={wishlistBusy}
          >
            {saved ? "\u2665 Saved" : "\u2661 Save to Wishlist"}
          </button>

          {canManage && (
            <button
              type="button"
              className="btn btn-danger-outline btn-sm"
              onClick={() => {
                setDeleteError("");
                setShowDeleteModal(true);
              }}
              disabled={isDeleting}
            >
              Delete Listing
            </button>
          )}
        </div>
      </div>

      {deleteError && (
        <div className="status-box error-box" role="alert">
          <div className="error-icon" aria-hidden="true">
            !
          </div>
          <div className="error-content">
            <h3 className="error-title">Could not delete listing</h3>
            <p className="error-text">{deleteError}</p>
          </div>
        </div>
      )}

      <div className="details-layout">
        <div className="details-gallery-col">
          <div className="details-image-card">
            <img
              src={displaySrc}
              alt={`${property.title} photo ${selectedPhotoIndex + 1}`}
              className="details-image"
              onError={() =>
                setBrokenPhotoUrls((prev) => new Set(prev).add(activeUrl))
              }
            />
            <span className="property-badge details-badge">
              {property.property_type} &bull; {statusMeta.purposeLabel}
            </span>

            {galleryImages.length > 1 && (
              <>
                <button
                  type="button"
                  className="gallery-nav-btn gallery-nav-btn--prev"
                  aria-label="Previous photo"
                  onClick={() =>
                    setSelectedPhotoIndex((prev) =>
                      prev === 0 ? galleryImages.length - 1 : prev - 1
                    )
                  }
                >
                  &lsaquo;
                </button>
                <button
                  type="button"
                  className="gallery-nav-btn gallery-nav-btn--next"
                  aria-label="Next photo"
                  onClick={() =>
                    setSelectedPhotoIndex((prev) =>
                      prev === galleryImages.length - 1 ? 0 : prev + 1
                    )
                  }
                >
                  &rsaquo;
                </button>
                <span className="gallery-counter">
                  {selectedPhotoIndex + 1} / {galleryImages.length}
                </span>
              </>
            )}
          </div>

          {galleryImages.length > 1 && (
            <div className="gallery-thumbs" aria-label="Property image gallery">
              {galleryImages.map((imgUrl, idx) => (
                <button
                  key={`${imgUrl}-${idx}`}
                  type="button"
                  className={`gallery-thumb-btn ${
                    idx === selectedPhotoIndex ? "gallery-thumb-btn--active" : ""
                  }`}
                  onClick={() => setSelectedPhotoIndex(idx)}
                  aria-label={`View photo ${idx + 1}`}
                >
                  <img
                    src={
                      brokenPhotoUrls.has(imgUrl)
                        ? FALLBACK_PROPERTY_IMAGE
                        : imgUrl
                    }
                    alt={`${property.title} thumbnail ${idx + 1}`}
                    className="gallery-thumb-img"
                    onError={() =>
                      setBrokenPhotoUrls((prev) => new Set(prev).add(imgUrl))
                    }
                  />
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="details-info-card">
          <div className="property-status-row">
            <span className={`status-pill ${statusMeta.className}`}>
              {statusMeta.label}
            </span>
            <span className="source-pill">{statusMeta.sourceLabel}</span>
            {property.contact_name && (
              <span className="source-pill">By {property.contact_name}</span>
            )}
          </div>

          {property.review_notes && (isOwner || isAdmin) && (
            <p className="review-note-banner">
              <strong>Admin Review Note:</strong> {property.review_notes}
            </p>
          )}

          <div className="details-price-block">
            <span className="details-price">
              {formatINR(property.price)}
              {property.listing_purpose === "rent" ? "/mo" : ""}
            </span>
            <span className="details-price-helper">
              ({formatCompactINR(property.price)})
            </span>
          </div>

          <h1 className="details-title">{property.title}</h1>
          <p className="details-location">
            <span aria-hidden="true">&#128205;</span> {property.location}
          </p>

          <div className="specs-grid">
            <div className="spec-box">
              <span className="spec-label">Property Type</span>
              <strong className="spec-value">{property.property_type}</strong>
            </div>
            <div className="spec-box">
              <span className="spec-label">Purpose</span>
              <strong className="spec-value">{statusMeta.purposeLabel}</strong>
            </div>
            <div className="spec-box">
              <span className="spec-label">Bedrooms</span>
              <strong className="spec-value">{property.bedrooms}</strong>
            </div>
            <div className="spec-box">
              <span className="spec-label">Bathrooms</span>
              <strong className="spec-value">{property.bathrooms}</strong>
            </div>
            <div className="spec-box">
              <span className="spec-label">Total Area</span>
              <strong className="spec-value">{formatArea(property.area_sqft)}</strong>
            </div>
          </div>

          {property.created_at && (
            <p className="details-date">
              Listed on {formatDate(property.created_at)}
            </p>
          )}

          {canManage && allowedStatusOptions.length > 0 && (
            <div className="verification-panel">
              <label htmlFor="verification-select" className="field-label">
                {isAdmin ? "Admin Verification Status" : "Submission Stage"}
              </label>
              <div className="verification-row">
                <select
                  id="verification-select"
                  className="field-input"
                  value={property.listing_status || "submitted"}
                  onChange={(e) => handleStatusChange(e.target.value)}
                  disabled={updatingStatus}
                >
                  {!allowedStatusOptions.some(
                    (o) => o.value === property.listing_status
                  ) && (
                    <option value={property.listing_status}>
                      {statusMeta.label}
                    </option>
                  )}
                  {allowedStatusOptions.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              {statusMessage && <p className="field-hint">{statusMessage}</p>}
              {statusError && (
                <p className="field-error" role="alert">
                  {statusError}
                </p>
              )}
            </div>
          )}

          <div className="details-actions">
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={() => {
                setShowEnquiry((prev) => !prev);
                setEnquirySent(false);
                setEnquiryError("");
              }}
            >
              {showEnquiry ? "Hide Enquiry Form" : "Contact Owner / Send Enquiry"}
            </button>
          </div>
        </div>
      </div>

      {showEnquiry && (
        <section className="enquiry-card" aria-label="Property enquiry form">
          <h2 className="details-section-heading">Contact Owner / Send Enquiry</h2>
          {enquirySent ? (
            <div className="alert-success" role="status">
              <span>
                Your enquiry for <strong>{property.title}</strong> has been
                saved and delivered to the listing owner&apos;s inbox.
              </span>
            </div>
          ) : (
            <form onSubmit={handleEnquirySubmit} className="enquiry-form" noValidate>
              <div className="enquiry-row">
                <div className="form-field">
                  <label htmlFor="enquiry-name" className="field-label">
                    Your Name *
                  </label>
                  <input
                    id="enquiry-name"
                    type="text"
                    className="field-input"
                    value={enquiryForm.sender_name}
                    onChange={(e) =>
                      setEnquiryForm({
                        ...enquiryForm,
                        sender_name: e.target.value,
                      })
                    }
                    placeholder="e.g., Aarav Sharma"
                    disabled={enquirySubmitting}
                    required
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="enquiry-email" className="field-label">
                    Email Address *
                  </label>
                  <input
                    id="enquiry-email"
                    type="email"
                    className="field-input"
                    value={enquiryForm.sender_email}
                    onChange={(e) =>
                      setEnquiryForm({
                        ...enquiryForm,
                        sender_email: e.target.value,
                      })
                    }
                    placeholder="e.g., aarav@example.com"
                    disabled={enquirySubmitting}
                    required
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="enquiry-phone" className="field-label">
                    Phone Number *
                  </label>
                  <input
                    id="enquiry-phone"
                    type="tel"
                    className="field-input"
                    value={enquiryForm.sender_phone}
                    onChange={(e) =>
                      setEnquiryForm({
                        ...enquiryForm,
                        sender_phone: e.target.value,
                      })
                    }
                    placeholder="e.g., +91 98765 43210"
                    disabled={enquirySubmitting}
                    required
                  />
                </div>
              </div>
              <div className="form-field">
                <label htmlFor="enquiry-message" className="field-label">
                  Message *
                </label>
                <textarea
                  id="enquiry-message"
                  rows="3"
                  className="field-input"
                  value={enquiryForm.message}
                  onChange={(e) =>
                    setEnquiryForm({ ...enquiryForm, message: e.target.value })
                  }
                  disabled={enquirySubmitting}
                  required
                />
              </div>
              {enquiryError && (
                <p className="field-error" role="alert">
                  {enquiryError}
                </p>
              )}
              <button
                type="submit"
                className="btn btn-primary"
                disabled={enquirySubmitting}
              >
                {enquirySubmitting ? "Sending Enquiry..." : "Submit Enquiry"}
              </button>
            </form>
          )}
        </section>
      )}

      <section className="details-description-card">
        <h2 className="details-section-heading">Property Description</h2>
        <p className="details-description-text">{property.description}</p>
      </section>

      <section className="details-description-card">
        <h2 className="details-section-heading">Location Map (OpenStreetMap)</h2>
        {pinnedOnMap ? (
          <PropertyMap
            properties={[property]}
            height="340px"
            showUnmappedList={false}
          />
        ) : (
          <p className="unmapped-detail-note">
            Coordinates have not been added for this listing yet, so no map pin
            is plotted.
          </p>
        )}
      </section>

      {canManage && (
        <section className="details-description-card">
          <div className="section-header">
            <h2 className="details-section-heading">
              Received Enquiries ({propertyEnquiries.length})
            </h2>
            <Link to="/enquiries" className="btn btn-outline btn-sm">
              Open Full Inbox
            </Link>
          </div>
          {loadingEnquiries ? (
            <LoadingSpinner message="Loading enquiries..." />
          ) : propertyEnquiries.length === 0 ? (
            <p className="unmapped-detail-note">
              No enquiries have been submitted for this listing yet.
            </p>
          ) : (
            <div className="enquiry-inbox-list">
              {propertyEnquiries.map((item) => (
                <div key={item.id} className="enquiry-inbox-card">
                  <div className="enquiry-sender-row">
                    <span>
                      <strong>{item.sender_name}</strong>
                    </span>
                    <span>{item.sender_email}</span>
                    <span>{item.sender_phone}</span>
                    <span className="enquiry-date">
                      {formatDate(item.created_at)}
                    </span>
                  </div>
                  <p className="enquiry-inbox-message">{item.message}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {showDeleteModal && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
        >
          <div className="modal-card">
            <h2 id="delete-modal-title" className="modal-title">
              Confirm Property Deletion
            </h2>
            <p className="modal-text">
              Are you sure you want to permanently delete{" "}
              <strong>{property.title}</strong>?
            </p>
            <p className="modal-meta">
              {property.location} &bull; {formatINR(property.price)}
            </p>
            <p className="modal-warning">
              This action removes the listing from MongoDB, search results, and
              the OpenStreetMap view and cannot be undone.
            </p>
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => setShowDeleteModal(false)}
                disabled={isDeleting}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleConfirmDelete}
                disabled={isDeleting}
              >
                {isDeleting ? "Deleting..." : "Confirm Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default PropertyDetailsPage;
