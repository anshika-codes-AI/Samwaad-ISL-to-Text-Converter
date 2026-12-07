import { Link, useLocation } from "react-router-dom";
import Logo from "../Logo/Logo";
import "./Footer.css";

const Footer = () => {
  const { pathname } = useLocation();

  // The translate workspace is a full-screen tool; keep it uncluttered.
  if (pathname === "/recognition") return null;

  return (
    <footer className="footer">
      <div className="container footer-inner">
        <div className="footer-brand">
          <Logo />
          <p>Indian Sign Language to text and speech, live from your camera.</p>
        </div>
        <nav className="footer-links" aria-label="Footer">
          <Link to="/recognition">Translate</Link>
          <Link to="/dictionary">Dictionary</Link>
          <Link to="/history">History</Link>
          <Link to="/about">About</Link>
        </nav>
      </div>
    </footer>
  );
};

export default Footer;
