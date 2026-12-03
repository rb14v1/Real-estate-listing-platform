import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import logoUrl from "../assets/logo.svg";
import { useAuth } from "../context/AuthContext";

/**
 * Top navigation bar with EstateFinder branding, saved properties, enquiries, admin link, and auth controls.
 */
function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { user, savedCount, logout } = useAuth();
  const navigate = useNavigate();

  const closeMenu = () => setMenuOpen(false);

  const handleLogout = () => {
    logout();
    closeMenu();
    navigate("/");
  };

  return (
    <header className="navbar-wrapper">
      <nav className="container navbar" aria-label="Main navigation">
        <Link to="/" className="brand-link" onClick={closeMenu}>
          <img
            src={logoUrl}
            alt="EstateFinder logo"
            className="brand-logo"
            width="36"
            height="36"
          />
          <span className="brand-text">
            Estate<span className="brand-accent">Finder</span>
          </span>
        </Link>

        <button
          type="button"
          className="menu-toggle"
          aria-expanded={menuOpen}
          aria-controls="primary-nav-links"
          aria-label="Toggle navigation menu"
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          <span className="menu-toggle-bar" />
          <span className="menu-toggle-bar" />
          <span className="menu-toggle-bar" />
        </button>

        <div
          id="primary-nav-links"
          className={`nav-links ${menuOpen ? "nav-links--open" : ""}`}
        >
          <NavLink
            to="/"
            end
            onClick={closeMenu}
            className={({ isActive }) =>
              `nav-link ${isActive ? "nav-link--active" : ""}`
            }
          >
            Browse
          </NavLink>

          <NavLink
            to="/saved"
            onClick={closeMenu}
            className={({ isActive }) =>
              `nav-link ${isActive ? "nav-link--active" : ""}`
            }
          >
            Saved{user && savedCount > 0 ? ` (${savedCount})` : ""}
          </NavLink>

          {user && (
            <NavLink
              to="/enquiries"
              onClick={closeMenu}
              className={({ isActive }) =>
                `nav-link ${isActive ? "nav-link--active" : ""}`
              }
            >
              Enquiries
            </NavLink>
          )}

          {user?.role === "admin" && (
            <NavLink
              to="/admin"
              onClick={closeMenu}
              className={({ isActive }) =>
                `nav-link nav-link-admin ${isActive ? "nav-link--active" : ""}`
              }
            >
              Admin Review
            </NavLink>
          )}

          <NavLink
            to="/add-property"
            onClick={closeMenu}
            className={({ isActive }) =>
              `btn btn-primary nav-cta ${isActive ? "nav-cta--active" : ""}`
            }
          >
            + Add Property
          </NavLink>

          {user ? (
            <div className="nav-user-group">
              <span className="nav-user-pill" title={user.email}>
                {user.name} ({user.role})
              </span>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={handleLogout}
              >
                Sign Out
              </button>
            </div>
          ) : (
            <NavLink
              to="/auth"
              onClick={closeMenu}
              className={({ isActive }) =>
                `btn btn-outline btn-sm ${isActive ? "nav-link--active" : ""}`
              }
            >
              Sign In
            </NavLink>
          )}
        </div>
      </nav>
    </header>
  );
}

export default Navbar;
