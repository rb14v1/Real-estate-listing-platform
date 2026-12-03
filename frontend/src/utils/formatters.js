/**
 * Formatting helpers, status metadata, and fallback assets for EstateFinder.
 */

export const PROPERTY_TYPES = [
  "Apartment",
  "House",
  "Villa",
  "Plot",
  "Commercial",
];

export const LISTING_PURPOSE_OPTIONS = [
  { value: "sale", label: "For Sale" },
  { value: "rent", label: "For Rent" },
];

export const SORT_OPTIONS = [
  { value: "newest", label: "Newest Listings" },
  { value: "price_asc", label: "Price: Low to High" },
  { value: "price_desc", label: "Price: High to Low" },
  { value: "area_asc", label: "Area: Small to Large" },
  { value: "area_desc", label: "Area: Large to Small" },
];

export const LISTING_STATUS_OPTIONS = [
  { value: "submitted", label: "Submitted" },
  { value: "pending_verification", label: "Pending Verification" },
  { value: "verified", label: "Verified" },
  { value: "rejected", label: "Rejected" },
];

export const SOURCE_TYPE_LABELS = {
  sample: "Sample Demo",
  owner: "Owner",
  agent: "Agent",
};

/**
 * Embedded SVG fallback image used when an external property image fails to load.
 */
export const FALLBACK_PROPERTY_IMAGE =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(`
    <svg xmlns="http://www.w3.org/2000/svg" width="800" height="520" viewBox="0 0 800 520" fill="none">
      <rect width="800" height="520" fill="#F0FDF4"/>
      <rect x="40" y="40" width="720" height="440" rx="20" fill="#DCFCE7" stroke="#86EFAC" stroke-width="2"/>
      <path d="M400 155L255 270H295V380H365V305H435V380H505V270H545L400 155Z" fill="#15803D"/>
      <text x="400" y="430" text-anchor="middle" font-family="Arial, sans-serif" font-size="22" font-weight="600" fill="#166534">
        EstateFinder Property Preview
      </text>
    </svg>
  `);

/**
 * Format numeric price into readable Indian Rupee format (e.g., ₹1,85,00,000).
 */
export function formatINR(amount) {
  if (typeof amount !== "number" || Number.isNaN(amount)) {
    return "₹0";
  }
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Format large Indian prices into compact Crore / Lakh labels (e.g., ₹1.85 Cr).
 */
export function formatCompactINR(amount) {
  if (typeof amount !== "number" || Number.isNaN(amount)) {
    return "";
  }
  if (amount >= 10_000_000) {
    return `₹${(amount / 10_000_000).toFixed(2).replace(/\.00$/, "")} Cr`;
  }
  if (amount >= 100_000) {
    return `₹${(amount / 100_000).toFixed(2).replace(/\.00$/, "")} L`;
  }
  return formatINR(amount);
}

/**
 * Format area in square feet with Indian grouping.
 */
export function formatArea(areaSqft) {
  if (typeof areaSqft !== "number" || Number.isNaN(areaSqft)) {
    return "0 sq. ft.";
  }
  return `${new Intl.NumberFormat("en-IN").format(areaSqft)} sq. ft.`;
}

/**
 * Format ISO timestamp into a concise readable date.
 */
export function formatDate(isoDate) {
  if (!isoDate) return "";
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return "";
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

/**
 * Return true only if a property has valid numeric WGS84 coordinates.
 */
export function hasValidCoordinates(property) {
  return (
    typeof property?.latitude === "number" &&
    typeof property?.longitude === "number" &&
    Number.isFinite(property.latitude) &&
    Number.isFinite(property.longitude)
  );
}

/**
 * Return normalized array of gallery image URLs for a property.
 */
export function getPropertyImages(property) {
  if (Array.isArray(property?.image_urls) && property.image_urls.length > 0) {
    return property.image_urls;
  }
  if (property?.image_url) {
    return [property.image_url];
  }
  return [FALLBACK_PROPERTY_IMAGE];
}

/**
 * Derive display labels and CSS classes for verification and source badges.
 */
export function getStatusMeta(property) {
  const isSample = Boolean(property?.is_sample || property?.source_type === "sample");
  const status = property?.listing_status || "submitted";

  const statusMap = {
    verified: { label: "✓ Verified", className: "status-pill--verified" },
    pending_verification: {
      label: "Pending Verification",
      className: "status-pill--pending",
    },
    rejected: { label: "Rejected", className: "status-pill--rejected" },
    submitted: { label: "Submitted", className: "status-pill--submitted" },
  };

  // Sample demo listings must never show an admin-verified badge
  const effectiveStatus = isSample && status === "verified" ? "submitted" : status;
  const statusInfo = statusMap[effectiveStatus] || statusMap.submitted;

  const sourceLabel = isSample
    ? "Sample Demo"
    : SOURCE_TYPE_LABELS[property?.source_type] || "Owner";

  return {
    ...statusInfo,
    isSample,
    sourceLabel,
    purposeLabel: property?.listing_purpose === "rent" ? "For Rent" : "For Sale",
  };
}
