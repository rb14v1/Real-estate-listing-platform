import { useEffect } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import { Link } from "react-router-dom";
import "leaflet/dist/leaflet.css";
import {
  FALLBACK_PROPERTY_IMAGE,
  formatCompactINR,
  formatINR,
  getStatusMeta,
  hasValidCoordinates,
} from "../utils/formatters";

const INDIA_CENTER = [20.5937, 78.9629];

// Inline SVG pin icon avoids broken marker PNG paths under bundlers
const propertyPinIcon = L.divIcon({
  className: "estate-map-pin-wrapper",
  html: `<div class="estate-map-pin" aria-hidden="true"><span></span></div>`,
  iconSize: [28, 36],
  iconAnchor: [14, 36],
  popupAnchor: [0, -34],
});

/**
 * Automatically fits the Leaflet viewport to currently displayed property markers.
 */
function MapBoundsUpdater({ properties }) {
  const map = useMap();

  useEffect(() => {
    if (properties.length === 0) {
      map.setView(INDIA_CENTER, 5);
      return;
    }

    if (properties.length === 1) {
      map.setView([properties[0].latitude, properties[0].longitude], 13);
      return;
    }

    const bounds = L.latLngBounds(
      properties.map((item) => [item.latitude, item.longitude])
    );
    map.fitBounds(bounds, { padding: [45, 45], maxZoom: 14 });
  }, [map, properties]);

  return null;
}

/**
 * Free OpenStreetMap + Leaflet interactive map synchronized with search & filters.
 */
function PropertyMap({ properties, height = "520px", showUnmappedList = true }) {
  const mappable = properties.filter(hasValidCoordinates);
  const unmapped = properties.filter((item) => !hasValidCoordinates(item));

  return (
    <div className="map-section">
      <div className="map-wrapper" style={{ height }}>
        <MapContainer
          center={INDIA_CENTER}
          zoom={5}
          scrollWheelZoom={true}
          className="leaflet-container-custom"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <MapBoundsUpdater properties={mappable} />

          {mappable.map((property) => {
            const statusMeta = getStatusMeta(property);
            return (
              <Marker
                key={property.id}
                position={[property.latitude, property.longitude]}
                icon={propertyPinIcon}
              >
                <Popup maxWidth={270} minWidth={230}>
                  <div className="map-popup">
                    <img
                      src={property.image_url || FALLBACK_PROPERTY_IMAGE}
                      alt={property.title}
                      className="map-popup-image"
                      onError={(e) => {
                        e.currentTarget.src = FALLBACK_PROPERTY_IMAGE;
                      }}
                    />
                    <div className="map-popup-badges">
                      <span className="map-popup-type">
                        {property.property_type} &bull; {statusMeta.purposeLabel}
                      </span>
                      <span className={`status-pill ${statusMeta.className}`}>
                        {statusMeta.label}
                      </span>
                      {statusMeta.isSample && (
                        <span className="source-pill">{statusMeta.sourceLabel}</span>
                      )}
                    </div>
                    <h4 className="map-popup-title">{property.title}</h4>
                    <p className="map-popup-price">
                      {formatINR(property.price)}{" "}
                      <span className="map-popup-compact">
                        ({formatCompactINR(property.price)})
                      </span>
                    </p>
                    <p className="map-popup-location">{property.location}</p>
                    <Link
                      to={`/properties/${property.id}`}
                      className="map-popup-link"
                    >
                      View Details &rarr;
                    </Link>
                  </div>
                </Popup>
              </Marker>
            );
          })}
        </MapContainer>
      </div>

      {showUnmappedList && unmapped.length > 0 && (
        <div className="unmapped-notice" role="status">
          <div className="unmapped-header">
            <strong>
              {unmapped.length}{" "}
              {unmapped.length === 1 ? "listing has" : "listings have"} no map
              coordinates yet
            </strong>
            <span>
              Listings without coordinates are never placed at invented map
              locations. View them below or switch to List View.
            </span>
          </div>
          <ul className="unmapped-list">
            {unmapped.map((item) => (
              <li key={item.id}>
                <Link to={`/properties/${item.id}`} className="unmapped-item-link">
                  <span>{item.title}</span>
                  <span className="unmapped-item-meta">
                    {item.location} &bull; {formatCompactINR(item.price)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default PropertyMap;
