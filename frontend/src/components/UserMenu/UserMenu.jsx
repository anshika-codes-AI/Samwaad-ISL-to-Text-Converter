import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut, Settings, History } from "lucide-react";
import { logoutUser } from "../../services/authService";
import "./UserMenu.css";

const UserMenu = ({ user }) => {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    };
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const go = (path) => {
    setOpen(false);
    navigate(path);
  };

  const handleLogout = () => {
    logoutUser();
    navigate("/");
    window.location.reload();
  };

  const initial = user.name?.trim().charAt(0).toUpperCase() || "?";

  return (
    <div className="user-menu" ref={ref}>
      <button
        className="user-avatar"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Account menu for ${user.name}`}
      >
        {initial}
      </button>

      {open && (
        <div className="user-dropdown pop-in" role="menu">
          <div className="user-dropdown-head">
            <strong>{user.name}</strong>
            <span>{user.email}</span>
          </div>
          <button role="menuitem" onClick={() => go("/history")}>
            <History aria-hidden="true" /> Saved sessions
          </button>
          <button role="menuitem" onClick={() => go("/settings")}>
            <Settings aria-hidden="true" /> Settings
          </button>
          <button role="menuitem" className="user-logout" onClick={handleLogout}>
            <LogOut aria-hidden="true" /> Sign out
          </button>
        </div>
      )}
    </div>
  );
};

export default UserMenu;
