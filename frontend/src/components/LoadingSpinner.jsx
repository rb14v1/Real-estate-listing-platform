/**
 * Reusable accessible loading indicator.
 */
function LoadingSpinner({ message = "Loading properties..." }) {
  return (
    <div className="status-box loading-box" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <p className="status-text">{message}</p>
    </div>
  );
}

export default LoadingSpinner;
