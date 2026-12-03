import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";
import { useAuth } from "../context/AuthContext";
import { fetchMyEnquiries } from "../services/api";
import { formatDate } from "../utils/formatters";

/**
 * Owner inbox page displaying enquiries received for the authenticated owner's listings.
 */
function EnquiriesPage() {
  const { user, authLoading } = useAuth();

  const [enquiries, setEnquiries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadEnquiries = useCallback(async () => {
    if (!user) {
      setEnquiries([]);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await fetchMyEnquiries();
      setEnquiries(data.enquiries || []);
    } catch (err) {
      setError(err.message || "Could not load your received enquiries.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (!authLoading) {
      loadEnquiries();
    }
  }, [authLoading, loadEnquiries]);

  if (authLoading || loading) {
    return (
      <div className="container page-container">
        <LoadingSpinner message="Loading property enquiries..." />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="container page-container">
        <div className="auth-gate-card">
          <h1 className="form-page-title">Sign In to View Enquiries</h1>
          <p className="form-page-subtitle">
            Only listing owners can view buyer and renter enquiries submitted
            for their properties.
          </p>
          <div className="auth-gate-actions">
            <Link
              to="/auth"
              state={{ from: "/enquiries" }}
              className="btn btn-primary btn-lg"
            >
              Sign In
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
          <h1 className="section-title">Property Enquiries Inbox</h1>
          <p className="section-subtitle">
            <strong>{enquiries.length}</strong>{" "}
            {enquiries.length === 1 ? "enquiry" : "enquiries"} received for{" "}
            {user.role === "admin" ? "all properties" : "your listings"}
          </p>
        </div>
        <Link to="/" className="btn btn-outline">
          Back to Listings
        </Link>
      </div>

      {error ? (
        <ErrorMessage
          title="Could not load enquiries"
          message={error}
          onRetry={loadEnquiries}
        />
      ) : enquiries.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon" aria-hidden="true">
            &#9993;
          </div>
          <h2 className="empty-title">No enquiries yet</h2>
          <p className="empty-text">
            When prospective buyers or renters submit an enquiry on one of your
            listings, their contact details and message will appear here.
          </p>
          <div className="empty-actions">
            <Link to="/add-property" className="btn btn-primary">
              Submit a Listing
            </Link>
          </div>
        </div>
      ) : (
        <div className="enquiry-inbox-list">
          {enquiries.map((item) => (
            <article key={item.id} className="enquiry-inbox-card">
              <div className="enquiry-inbox-header">
                <div>
                  <Link
                    to={`/properties/${item.property_id}`}
                    className="enquiry-property-link"
                  >
                    {item.property_title}
                  </Link>
                  <p className="enquiry-property-loc">{item.property_location}</p>
                </div>
                <span className="enquiry-date">{formatDate(item.created_at)}</span>
              </div>

              <div className="enquiry-sender-row">
                <span>
                  <strong>From:</strong> {item.sender_name}
                </span>
                <span>
                  <strong>Email:</strong> {item.sender_email}
                </span>
                <span>
                  <strong>Phone:</strong> {item.sender_phone}
                </span>
              </div>

              <p className="enquiry-inbox-message">{item.message}</p>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

export default EnquiriesPage;
