import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";
import { useAuth } from "../context/AuthContext";
import { fetchAdminListings, reviewAdminListing } from "../services/api";
import {
  LISTING_STATUS_OPTIONS,
  formatCompactINR,
  formatDate,
  getStatusMeta,
} from "../utils/formatters";

/**
 * Administrator-only listing verification dashboard.
 */
function AdminReviewPage() {
  const { user, authLoading } = useAuth();

  const [listings, setListings] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reviewNotesById, setReviewNotesById] = useState({});
  const [busyId, setBusyId] = useState("");
  const [actionMessage, setActionMessage] = useState("");

  const loadQueue = useCallback(async () => {
    if (!user || user.role !== "admin") {
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await fetchAdminListings(statusFilter, false);
      setListings(data.properties || []);
    } catch (err) {
      setError(err.message || "Failed to load admin review queue.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, user]);

  useEffect(() => {
    if (!authLoading) {
      loadQueue();
    }
  }, [authLoading, loadQueue]);

  const handleDecision = async (propertyId, decision) => {
    setBusyId(propertyId);
    setActionMessage("");
    setError("");
    try {
      const updated = await reviewAdminListing(propertyId, {
        decision,
        review_notes: reviewNotesById[propertyId] || null,
      });
      setListings((prev) =>
        prev.map((item) => (item.id === propertyId ? updated : item))
      );
      setActionMessage(`Updated "${updated.title}" to ${updated.listing_status}.`);
    } catch (err) {
      setError(err.message || "Could not submit review decision.");
    } finally {
      setBusyId("");
    }
  };

  if (authLoading || loading) {
    return (
      <div className="container page-container">
        <LoadingSpinner message="Loading admin verification queue..." />
      </div>
    );
  }

  if (!user || user.role !== "admin") {
    return (
      <div className="container page-container">
        <div className="auth-gate-card">
          <h1 className="form-page-title">Administrator Access Required</h1>
          <p className="form-page-subtitle">
            Only authorized administrators can review, approve, or reject
            submitted property listings. Sample demo listings are kept separate
            and cannot be marked as verified.
          </p>
          <div className="auth-gate-actions">
            <Link to="/" className="btn btn-primary">
              Return to Listings
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container page-container">
      <div className="section-header">
        <div>
          <h1 className="section-title">Admin Listing Verification</h1>
          <p className="section-subtitle">
            Approve genuine owner/agent listings to display the{" "}
            <strong>Verified</strong> badge, or reject incomplete submissions.
          </p>
        </div>

        <div className="header-controls">
          <select
            aria-label="Filter review queue by status"
            className="field-input"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All Non-Sample Listings</option>
            {LISTING_STATUS_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {actionMessage && (
        <div className="alert-success" role="status">
          <span>{actionMessage}</span>
        </div>
      )}

      {error && (
        <ErrorMessage
          title="Review action error"
          message={error}
          onRetry={loadQueue}
        />
      )}

      {listings.length === 0 ? (
        <div className="empty-state">
          <h2 className="empty-title">No listings in this review queue</h2>
          <p className="empty-text">
            Owner and agent submissions will appear here for approval or
            rejection. Sample demo listings are excluded automatically.
          </p>
        </div>
      ) : (
        <div className="admin-queue-list">
          {listings.map((item) => {
            const statusMeta = getStatusMeta(item);
            const isBusy = busyId === item.id;
            return (
              <article key={item.id} className="admin-queue-card">
                <div className="admin-queue-top">
                  <div>
                    <div className="property-status-row">
                      <span className={`status-pill ${statusMeta.className}`}>
                        {statusMeta.label}
                      </span>
                      <span className="source-pill">{statusMeta.sourceLabel}</span>
                      <span className="source-pill">{statusMeta.purposeLabel}</span>
                    </div>
                    <Link
                      to={`/properties/${item.id}`}
                      className="enquiry-property-link"
                    >
                      {item.title}
                    </Link>
                    <p className="enquiry-property-loc">
                      {item.location} &bull; {formatCompactINR(item.price)} &bull;{" "}
                      Submitted {formatDate(item.created_at)}
                    </p>
                  </div>
                </div>

                <div className="form-field">
                  <label
                    htmlFor={`notes-${item.id}`}
                    className="field-label"
                  >
                    Reviewer Notes (Optional)
                  </label>
                  <input
                    id={`notes-${item.id}`}
                    type="text"
                    className="field-input"
                    placeholder="e.g., Ownership documents confirmed, or missing property details..."
                    value={
                      reviewNotesById[item.id] ?? item.review_notes ?? ""
                    }
                    onChange={(e) =>
                      setReviewNotesById((prev) => ({
                        ...prev,
                        [item.id]: e.target.value,
                      }))
                    }
                    disabled={isBusy}
                  />
                </div>

                <div className="admin-actions">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => handleDecision(item.id, "verified")}
                    disabled={isBusy}
                  >
                    Approve (Verified)
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() =>
                      handleDecision(item.id, "pending_verification")
                    }
                    disabled={isBusy}
                  >
                    Mark Pending
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger-outline btn-sm"
                    onClick={() => handleDecision(item.id, "rejected")}
                    disabled={isBusy}
                  >
                    Reject Listing
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default AdminReviewPage;
