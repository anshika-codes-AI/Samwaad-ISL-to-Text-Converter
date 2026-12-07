import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { ArrowUpRight, Menu, X } from "lucide-react";
import Logo from "../Logo/Logo";
import UserMenu from "../UserMenu/UserMenu";
import ThemeToggle from "../ThemeToggle/ThemeToggle";
import { getCurrentUser } from "../../services/authService";
import "./Navbar.css";

const LEFT_LINKS = [
  { to: "/", label: "Home", end: true },
  { to: "/dictionary", label: "Dictionary" },
  { to: "/about", label: "About" }
];

const RIGHT_LINKS = [
  { to: "/history", label: "History" },
  { to: "/settings", label: "Settings" }
];

const ALL_LINKS = [{ to: "/recognition", label: "Translate" }, ...LEFT_LINKS, ...RIGHT_LINKS];

const Navbar = () => {
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const user = getCurrentUser();

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className={`navbar ${scrolled ? "is-scrolled" : ""}`}>
      <div className="container navbar-inner">
        <nav className="nav-side nav-left" aria-label="Main">
          {LEFT_LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className="nav-link">
              {l.label}
            </NavLink>
          ))}
        </nav>

        <Link to="/" className="navbar-brand" aria-label="Samwaad home">
          <Logo />
        </Link>

        <div className="nav-side nav-right">
          {RIGHT_LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} className="nav-link nav-link-desktop">
              {l.label}
            </NavLink>
          ))}
          <ThemeToggle />
          {user ? (
            <UserMenu user={user} />
          ) : (
            <NavLink to="/login" className="nav-link nav-link-desktop">Sign in</NavLink>
          )}
          <Link to="/recognition" className="btn btn-sm btn-secondary btn-arrow nav-cta">
            Translate
            <span className="arrow-dot"><ArrowUpRight aria-hidden="true" /></span>
          </Link>
          <button
            className="icon-btn navbar-burger"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label={open ? "Close menu" : "Open menu"}
          >
            {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </button>
        </div>
      </div>

      {open && (
        <nav id="mobile-nav" className="mobile-nav" aria-label="Main">
          {ALL_LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className="mobile-link">
              {l.label}
            </NavLink>
          ))}
          {!user && (
            <Link to="/login" className="btn btn-primary mobile-signin">
              Sign in
            </Link>
          )}
        </nav>
      )}
    </header>
  );
};

export default Navbar;
