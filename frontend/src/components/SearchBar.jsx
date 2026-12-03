import {
  LISTING_PURPOSE_OPTIONS,
  LISTING_STATUS_OPTIONS,
  PROPERTY_TYPES,
  SORT_OPTIONS,
} from "../utils/formatters";

/**
 * Advanced search, multi-criteria filter, and sorting bar synchronized with List and Map views.
 */
function SearchBar({
  filters,
  onFilterChange,
  onSearchSubmit,
  onClearFilters,
  hasActiveFilters,
  disabled = false,
}) {
  const handleInputChange = (event) => {
    const { name, value } = event.target;
    onFilterChange(name, value);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    onSearchSubmit();
  };

  return (
    <form
      className="search-card"
      onSubmit={handleSubmit}
      aria-label="Search, filter, and sort properties"
    >
      <div className="search-grid">
        <div className="form-field search-field-wide">
          <label htmlFor="search-query" className="field-label">
            City, Locality, or Title
          </label>
          <input
            id="search-query"
            name="search"
            type="text"
            className="field-input"
            placeholder="e.g., Indiranagar, Bengaluru, Pune..."
            value={filters.search}
            onChange={handleInputChange}
            disabled={disabled}
          />
        </div>

        <div className="form-field">
          <label htmlFor="filter-purpose" className="field-label">
            Sale or Rent
          </label>
          <select
            id="filter-purpose"
            name="listingPurpose"
            className="field-input"
            value={filters.listingPurpose}
            onChange={handleInputChange}
            disabled={disabled}
          >
            <option value="">Sale &amp; Rent</option>
            {LISTING_PURPOSE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="filter-type" className="field-label">
            Property Type
          </label>
          <select
            id="filter-type"
            name="propertyType"
            className="field-input"
            value={filters.propertyType}
            onChange={handleInputChange}
            disabled={disabled}
          >
            <option value="">All Types</option>
            {PROPERTY_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="filter-bedrooms" className="field-label">
            Bedrooms
          </label>
          <select
            id="filter-bedrooms"
            name="bedrooms"
            className="field-input"
            value={filters.bedrooms}
            onChange={handleInputChange}
            disabled={disabled}
          >
            <option value="">Any</option>
            <option value="0">0 (Plot / Studio)</option>
            <option value="1">1 Bedroom</option>
            <option value="2">2 Bedrooms</option>
            <option value="3">3 Bedrooms</option>
            <option value="4+">4+ Bedrooms</option>
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="filter-min-price" className="field-label">
            Min Price (₹)
          </label>
          <input
            id="filter-min-price"
            name="minPrice"
            type="number"
            min="0"
            step="100000"
            className="field-input"
            placeholder="e.g., 2500000"
            value={filters.minPrice}
            onChange={handleInputChange}
            disabled={disabled}
          />
        </div>

        <div className="form-field">
          <label htmlFor="filter-max-price" className="field-label">
            Max Price (₹)
          </label>
          <input
            id="filter-max-price"
            name="maxPrice"
            type="number"
            min="0"
            step="100000"
            className="field-input"
            placeholder="e.g., 30000000"
            value={filters.maxPrice}
            onChange={handleInputChange}
            disabled={disabled}
          />
        </div>

        <div className="form-field">
          <label htmlFor="filter-min-area" className="field-label">
            Min Area (sq. ft.)
          </label>
          <input
            id="filter-min-area"
            name="minArea"
            type="number"
            min="0"
            step="100"
            className="field-input"
            placeholder="e.g., 600"
            value={filters.minArea}
            onChange={handleInputChange}
            disabled={disabled}
          />
        </div>

        <div className="form-field">
          <label htmlFor="filter-max-area" className="field-label">
            Max Area (sq. ft.)
          </label>
          <input
            id="filter-max-area"
            name="maxArea"
            type="number"
            min="0"
            step="100"
            className="field-input"
            placeholder="e.g., 3500"
            value={filters.maxArea}
            onChange={handleInputChange}
            disabled={disabled}
          />
        </div>

        <div className="form-field">
          <label htmlFor="filter-status" className="field-label">
            Verification Status
          </label>
          <select
            id="filter-status"
            name="listingStatus"
            className="field-input"
            value={filters.listingStatus}
            onChange={handleInputChange}
            disabled={disabled}
          >
            <option value="">All Statuses</option>
            {LISTING_STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="filter-sort" className="field-label">
            Sort By
          </label>
          <select
            id="filter-sort"
            name="sortBy"
            className="field-input"
            value={filters.sortBy}
            onChange={handleInputChange}
            disabled={disabled}
          >
            {SORT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="search-actions">
        <button
          type="submit"
          className="btn btn-primary"
          disabled={disabled}
        >
          Apply Filters
        </button>
        {hasActiveFilters && (
          <button
            type="button"
            className="btn btn-outline"
            onClick={onClearFilters}
            disabled={disabled}
          >
            Clear All Filters
          </button>
        )}
      </div>
    </form>
  );
}

export default SearchBar;
