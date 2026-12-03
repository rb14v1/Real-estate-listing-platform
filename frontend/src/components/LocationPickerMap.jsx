import { useEffect } from "react";
import L from "leaflet";
import {
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

const INDIA_CENTER = [20.5937, 78.9629];

const pickerPinIcon = L.divIcon({
  className: "estate-map-pin-wrapper",
  html: `<div class="estate-map-pin" aria-hidden="true"><span></span></div>`,
  iconSize: [28, 36],
  iconAnchor: [14, 36],
});

function ClickHandler({ onPick }) {
  useMapEvents({
    click(event) {
      onPick(
        Number(event.latlng.lat.toFixed(6)),
        Number(event.latlng.lng.toFixed(6))
      );
    },
  });
  return null;
}

function CenterUpdater({ latitude, longitude }) {
  const map = useMap();
  useEffect(() => {
    if (
      typeof latitude === "number" &&
      typeof longitude === "number" &&
      Number.isFinite(latitude) &&
      Number.isFinite(longitude)
    ) {
      map.setView([latitude, longitude], 13);
    }
  }, [map, latitude, longitude]);
  return null;
}

/**
 * Interactive OpenStreetMap coordinate picker for the Add Property form.
 */
function LocationPickerMap({ latitude, longitude, onPick }) {
  const hasCoords =
    typeof latitude === "number" &&
    typeof longitude === "number" &&
    Number.isFinite(latitude) &&
    Number.isFinite(longitude);

  return (
    <div className="picker-map-wrap">
      <MapContainer
        center={hasCoords ? [latitude, longitude] : INDIA_CENTER}
        zoom={hasCoords ? 13 : 5}
        scrollWheelZoom={true}
        className="leaflet-container-picker"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClickHandler onPick={onPick} />
        {hasCoords && (
          <>
            <CenterUpdater latitude={latitude} longitude={longitude} />
            <Marker position={[latitude, longitude]} icon={pickerPinIcon} />
          </>
        )}
      </MapContainer>
    </div>
  );
}

export default LocationPickerMap;
