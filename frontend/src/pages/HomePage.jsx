import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSpinner from "../components/LoadingSpinner";
import PropertyCard from "../components/PropertyCard";
import PropertyMap from "../components/PropertyMap";
import SearchBar from "../components/SearchBar";
import { fetchProperties } from "../services/api";
import { hasValidCoordinates } from "../utils/formatters";

const INITIAL_FILTERS = {
  search: "",
  listingPurpose: "",
  propertyType: "",
  listingStatus: "",
  minPrice: "",
  maxPrice: "",
  minArea: "",
  maxArea: "",
  bedrooms: "",
  sortBy: "newest",
};

/**
 * Home page featuring hero section, advanced search/filters/sorting, and List/Map view toggle.
 */
function HomePage() {
  const location = useLocation();
  const navigate = useNavigate();

  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(INITIAL_FILTERS);
  const [viewMode, setViewMode] = useState("list");
  const [properties, setProperties] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filterError, setFilterError] = useState("");
  const [flashMessage, setFlashMessage] = useState(
    location.state?.successMessage || ""
  );

  useEffect(() => {
    if (location.state?.successMessage) {
      navigate(location.pathname, { replace: true, state: {} });
    }
  }, [location.pathname, location.state, navigate]);

  const loadProperties = useCallback(async (activeFilters) => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchProperties(activeFilters);
      setProperties(data.properties || []);
      setTotal(data.total ?? (data.properties ? data.properties.length : 0));
    } catch (err) {
      setError(err.message || "Failed to load property listings.");
      setProperties([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProperties(appliedFilters);
  }, [appliedFilters, loadProperties]);

  const isNonDefaultFilterSet = (f) =>
    f.search !== "" ||
    f.listingPurpose !== "" ||
    f.propertyType !== "" ||
    f.listingStatus !== "" ||
    f.minPrice !== "" ||
    f.maxPrice !== "" ||
    f.minArea !== "" ||
    f.maxArea !== "" ||
    f.bedrooms !== "" ||
    f.sortBy !== "newest";

  const hasActiveFilters = isNonDefaultFilterSet(appliedFilters);
  const hasDraftFilters = isNonDefaultFilterSet(filters);
  const pinnedCount = properties.filter(hasValidCoordinates).length;

  const handleFilterChange = (name, value) => {
    setFilterError("");
    const updated = { ...filters, [name]: value };
    setFilters(updated);

    if (
      name === "propertyType" ||
      name === "listingPurpose" ||
      name === "bedrooms" ||
      name === "listingStatus" ||
      name === "sortBy"
    ) {
      setAppliedFilters(updated);
    }
  };

  const handleSearchSubmit = () => {
    const minP = filters.minPrice !== "" ? Number(filters.minPrice) : null;
    const maxP = filters.maxPrice !== "" ? Number(filters.maxPrice) : null;
    const minA = filters.minArea !== "" ? Number(filters.minArea) : null;
    const maxA = filters.maxArea !== "" ? Number(filters.maxArea) : null;

    if ((minP !== null && minP < 0) || (maxP !== null && maxP < 0)) {
      setFilterError("Price values cannot be negative.");
      return;
    }
    if (minP !== null && maxP !== null && minP > maxP) {
      setFilterError("Minimum price cannot be greater than maximum price.");
      return;
    }
    if ((minA !== null && minA < 0) || (maxA !== null && maxA < 0)) {
      setFilterError("Area values cannot be negative.");
      return;
    }
    if (minA !== null && maxA !== null && minA > maxA) {
      setFilterError("Minimum area cannot be greater than maximum area.");
      return;
    }

    setFilterError("");
    setAppliedFilters({ ...filters });
  };

  const handleClearFilters = () => {
    setFilterError("");
    setFilters(INITIAL_FILTERS);
    setAppliedFilters(INITIAL_FILTERS);
  };

  return (
    <div className="home-page">
      <section className="hero-section">
        <div className="container">
          <div className="hero-content">
            <span className="hero-eyebrow">
              OpenStreetMap Powered &bull; Direct Owner &amp; Agent Submissions
            </span>
            <h1 className="hero-title">
              Find a Place You&apos;ll Love to Call Home.
            </h1>
            <p className="hero-subtitle">
              Browse sale and rental properties across India with advanced
              filtering, saved wishlists, verified owner badges, and free
              OpenStreetMap exploration.
            </p>
          </div>

          <SearchBar
            filters={filters}
            onFilterChange={handleFilterChange}
            onSearchSubmit={handleSearchSubmit}
            onClearFilters={handleClearFilters}
            hasActiveFilters={hasActiveFilters || hasDraftFilters}
            disabled={loading}
          />

          {filterError && (
            <p className="inline-validation-error" role="alert">
              {filterError}
            </p>
          )}
        </div>
      </section>

      <section id="listings" className="container listings-section">
        {flashMessage && (
          <div className="alert-success" role="status">
            <span>{flashMessage}</span>
            <button
              type="button"
              className="alert-close"
              aria-label="Dismiss notification"
              onClick={() => setFlashMessage("")}
            >
              &times;
            </button>
          </div>
        )}

        <div className="section-header">
          <div>
            <h2 className="section-title">Available Properties</h2>
            {!loading && !error && (
              <p className="section-subtitle">
                Showing <strong>{total}</strong>{" "}
                {total === 1 ? "property" : "properties"}
                {hasActiveFilters ? " matching your criteria" : ""}
                {total > 0 ? ` (${pinnedCount} with map coordinates)` : ""}
              </p>
            )}
          </div>

          <div className="header-controls">
            <div className="view-toggle" role="group" aria-label="View mode">
              <button
                type="button"
                className={`view-toggle-btn ${
                  viewMode === "list" ? "view-toggle-btn--active" : ""
                }`}
                onClick={() => setViewMode("list")}
                aria-pressed={viewMode === "list"}
              >
                List View ({total})
              </button>
              <button
                type="button"
                className={`view-toggle-btn ${
                  viewMode === "map" ? "view-toggle-btn--active" : ""
                }`}
                onClick={() => setViewMode("map")}
                aria-pressed={viewMode === "map"}
              >
                Map View ({pinnedCount})
              </button>
            </div>

            <Link to="/add-property" className="btn btn-outline">
              + Submit Listing
            </Link>
          </div>
        </div>

        {loading ? (
          <LoadingSpinner message="Fetching property listings..." />
        ) : error ? (
          <ErrorMessage
            title="Could not load property listings"
            message={error}
            onRetry={() => loadProperties(appliedFilters)}
          />
        ) : properties.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon" aria-hidden="true">
              &#127969;
            </div>
            <h3 className="empty-title">
              {hasActiveFilters
                ? "No properties match your filters"
                : "No properties listed yet"}
            </h3>
            <p className="empty-text">
              {hasActiveFilters
                ? "Try widening your price or area range, changing property type, or clearing all filters."
                : "Be the first owner or agent to submit a real property listing on EstateFinder."}
            </p>
            <div className="empty-actions">
              {hasActiveFilters ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleClearFilters}
                >
                  Clear All Filters
                </button>
              ) : (
                <Link to="/add-property" className="btn btn-primary">
                  Submit Your First Listing
                </Link>
              )}
            </div>
          </div>
        ) : viewMode === "map" ? (
          <PropertyMap properties={properties} />
        ) : (
          <div className="property-grid">
            {properties.map((property) => (
              <PropertyCard key={property.id} property={property} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default HomePage;
