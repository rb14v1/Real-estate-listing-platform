import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/**
 * Owner and agent authentication page supporting Sign In and Registration.
 */
function AuthPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, register } = useAuth();

  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    role: "owner",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const redirectTo = location.state?.from || "/";

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (error) setError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting) return;

    if (!form.email.trim() || !form.password) {
      setError("Please enter your email and password.");
      return;
    }

    if (mode === "register") {
      if (form.name.trim().length < 2) {
        setError("Name must be at least 2 characters.");
        return;
      }
      if (form.password.length < 8) {
        setError("Password must be at least 8 characters long.");
        return;
      }
    }

    setSubmitting(true);
    setError("");
    try {
      if (mode === "login") {
        await login({
          email: form.email.trim(),
          password: form.password,
        });
      } else {
        await register({
          name: form.name.trim(),
          email: form.email.trim(),
          password: form.password,
          role: form.role,
        });
      }

      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message || "Authentication failed. Please try again.");
      setSubmitting(false);
    }
  };

  return (
    <div className="container page-container">
      <div className="back-row">
        <Link to="/" className="btn btn-outline btn-sm">
          &larr; Back to Listings
        </Link>
      </div>

      <div className="auth-card">
        <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            className={`auth-tab ${mode === "login" ? "auth-tab--active" : ""}`}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            className={`auth-tab ${mode === "register" ? "auth-tab--active" : ""}`}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create Account
          </button>
        </div>

        <h1 className="auth-title">
          {mode === "login" ? "Sign in to EstateFinder" : "Create an Owner or Agent Account"}
        </h1>
        <p className="auth-subtitle">
          {mode === "login"
            ? "Sign in to submit property listings and manage your own listings securely."
            : "Only authenticated owners and agents can create, edit, or delete their own listings."}
        </p>

        {error && (
          <div className="status-box error-box" role="alert">
            <div className="error-icon" aria-hidden="true">
              !
            </div>
            <div className="error-content">
              <p className="error-text">{error}</p>
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="property-form" noValidate>
          {mode === "register" && (
            <>
              <div className="form-field">
                <label htmlFor="auth-name" className="field-label">
                  Full Name *
                </label>
                <input
                  id="auth-name"
                  name="name"
                  type="text"
                  className="field-input"
                  placeholder="e.g., Priya Nair"
                  value={form.name}
                  onChange={handleChange}
                  disabled={submitting}
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="auth-role" className="field-label">
                  Account Role *
                </label>
                <select
                  id="auth-role"
                  name="role"
                  className="field-input"
                  value={form.role}
                  onChange={handleChange}
                  disabled={submitting}
                >
                  <option value="owner">Property Owner</option>
                  <option value="agent">Authorized Agent</option>
                </select>
              </div>
            </>
          )}

          <div className="form-field">
            <label htmlFor="auth-email" className="field-label">
              Email Address *
            </label>
            <input
              id="auth-email"
              name="email"
              type="email"
              className="field-input"
              placeholder="you@example.com"
              value={form.email}
              onChange={handleChange}
              disabled={submitting}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="auth-password" className="field-label">
              Password *
            </label>
            <input
              id="auth-password"
              name="password"
              type="password"
              className="field-input"
              placeholder={
                mode === "register" ? "Minimum 8 characters" : "Enter your password"
              }
              value={form.password}
              onChange={handleChange}
              disabled={submitting}
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg auth-submit-btn"
            disabled={submitting}
          >
            {submitting
              ? "Please wait..."
              : mode === "login"
                ? "Sign In"
                : "Create Account"}
          </button>
        </form>
      </div>
    </div>
  );
}

export default AuthPage;
