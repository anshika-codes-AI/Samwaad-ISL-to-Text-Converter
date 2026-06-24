import { useNavigate } from "react-router-dom";
import { getCurrentUser, logoutUser } from "../../services/authService";
import "./UserMenu.css";

const UserMenu = () => {
  const navigate = useNavigate();
  const user = getCurrentUser();

  if (!user) {
    return null;
  }

  const handleLogout = () => {
    logoutUser();
    navigate("/");
    window.location.reload();
  };

  return (
    <div className="user-menu">
      <div className="user-avatar">
        {user.name?.charAt(0).toUpperCase()}
      </div>

      <div className="user-info">
        <span>{user.name}</span>
        <small>{user.email}</small>
      </div>

      <button onClick={handleLogout}>
        Logout
      </button>
    </div>
  );
};

export default UserMenu;