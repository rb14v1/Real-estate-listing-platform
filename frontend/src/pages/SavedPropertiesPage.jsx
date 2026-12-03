import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";
import PropertyCard from "../components/PropertyCard";
import { useAuth } from "../context/AuthContext";
import { fetchWishlist } from "../services/api";

/**
 * Saved Properties wishlist page persisted per authenticated user in MongoDB.
 */
function SavedPropertiesPage() {
  const { user, authLoading } = useAuth();

  const [properties, setProperties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadSaved = useCallback(async () => {
    if (!user) {
      setProperties([]);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await fetchWishlist();
      setProperties(data.properties || []);
    } catch (err) {
      setError(err.message || "Could not load your saved properties.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (!authLoading) {
      loadSaved();
    }
  }, [authLoading, loadSaved]);

  const handleWishlistChange = (propertyId, saved) => {
    if (!saved) {
      setProperties((prev) => prev.filter((item) => item.id !== propertyId));
    }
  };

  if (authLoading || loading) {
    return (
      <div className="container page-container">
        <LoadingSpinner message="Loading saved properties..." />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="container page-container">
        <div className="auth-gate-card">
          <h1 className="form-page-title">Sign In to View Saved Properties</h1>
          <p className="form-page-subtitle">
            Your saved wishlist is stored securely per account in MongoDB so
            your favorites remain available whenever you sign back in.
          </p>
          <div className="auth-gate-actions">
            <Link
              to="/auth"
              state={{ from: "/saved" }}
              className="btn btn-primary btn-lg"
            >
              Sign In / Create Account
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
          <h1 className="section-title">Saved Properties</h1>
          <p className="section-subtitle">
            <strong>{properties.length}</strong>{" "}
            {properties.length === 1 ? "property" : "properties"} saved to{" "}
            {user.name}&apos;s wishlist
          </p>
        </div>
        <Link to="/" className="btn btn-outline">
          Browse More Listings
        </Link>
      </div>

      {error ? (
        <ErrorMessage
          title="Could not load wishlist"
          message={error}
          onRetry={loadSaved}
        />
      ) : properties.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon" aria-hidden="true">
            &#9825;
          </div>
          <h2 className="empty-title">Your wishlist is empty</h2>
          <p className="empty-text">
            Tap the heart icon on any property card or details page to save
            listings here for quick comparison later.
          </p>
          <div className="empty-actions">
            <Link to="/" className="btn btn-primary">
              Explore Properties
            </Link>
          </div>
        </div>
      ) : (
        <div className="property-grid">
          {properties.map((property) => (
            <PropertyCard
              key={property.id}
              property={property}
              onWishlistChange={handleWishlistChange}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default SavedPropertiesPage;
