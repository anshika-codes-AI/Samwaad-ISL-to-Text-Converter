import { Navigate, useLocation } from "react-router-dom";
import { isAuthenticated } from "../../services/authService";

const ProtectedRoute = ({ children }) => {
  const location = useLocation();

  if (!isAuthenticated()) {
    // Remember where the user was going (and any state, e.g. a sign to practise).
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return children;
};

export default ProtectedRoute;
