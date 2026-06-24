import { Link, NavLink } from "react-router-dom";
import "./Navbar.css";
import UserMenu from "../UserMenu/UserMenu";

const Navbar = () => {
  return (
    <nav className="navbar">
      <Link to="/" className="navbar-logo">
        <span className="logo-dot" />
        Samwaad
      </Link>

      <div className="navbar-links">
        <NavLink to="/" className="nav-link">Home</NavLink>
        <NavLink to="/recognition" className="nav-link">Recognition</NavLink>
        <NavLink to="/history" className="nav-link">History</NavLink>
        <NavLink to="/dictionary" className="nav-link">Dictionary</NavLink>
        <NavLink to="/about" className="nav-link">About</NavLink>
        <NavLink to="/settings" className="nav-link">Settings</NavLink>
      </div>

      <UserMenu />
    </nav>
  );
};

export default Navbar;