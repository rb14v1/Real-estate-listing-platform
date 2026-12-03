import { Link } from "react-router-dom";
import logoUrl from "../assets/logo.svg";

/**
 * Site footer with quick navigation links and project notes.
 */
function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <Link to="/" className="brand-link">
            <img
              src={logoUrl}
              alt="EstateFinder logo"
              className="brand-logo"
              width="32"
              height="32"
            />
            <span className="brand-text">
              Estate<span className="brand-accent">Finder</span>
            </span>
          </Link>
          <p className="footer-desc">
            Discover apartments, villas, independent homes, plots, and
            commercial spaces across India with transparent pricing.
          </p>
        </div>

        <div className="footer-column">
          <h4 className="footer-heading">Explore</h4>
          <ul className="footer-list">
            <li>
              <Link to="/">All Properties</Link>
            </li>
            <li>
              <Link to="/add-property">List a Property</Link>
            </li>
          </ul>
        </div>

        <div className="footer-column">
          <h4 className="footer-heading">Categories</h4>
          <ul className="footer-list">
            <li>Apartments &amp; Flats</li>
            <li>Independent Houses</li>
            <li>Luxury Villas</li>
            <li>Plots &amp; Commercial</li>
          </ul>
        </div>
      </div>

      <div className="container footer-bottom">
        <p>&copy; {currentYear} EstateFinder. Built for learning &amp; portfolio demonstration.</p>
      </div>
    </footer>
  );
}

export default Footer;
