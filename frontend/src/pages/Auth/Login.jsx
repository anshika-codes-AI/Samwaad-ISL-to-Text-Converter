import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle, ArrowRight } from "lucide-react";
import { loginUser } from "../../services/authService";
import AuthLayout from "./AuthLayout";
import PasswordField from "./PasswordField";

const Login = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from;
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setError("");
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const result = loginUser(form);
    if (!result.success) {
      setError(result.message);
      return;
    }
    navigate(from?.pathname || "/recognition", { replace: true, state: from?.state });
  };

  return (
    <AuthLayout>
      <form className="auth-form" onSubmit={handleSubmit}>
        <span className="eyebrow">Welcome back</span>
        <h1>Sign in</h1>
        <p className="auth-sub">Pick up your conversation where you left off.</p>

        {error && (
          <div className="auth-error" role="alert">
            <AlertCircle aria-hidden="true" /> {error}
          </div>
        )}

        <div className="field">
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            name="email"
            type="email"
            className="input"
            value={form.email}
            onChange={handleChange}
            autoComplete="email"
            required
          />
        </div>

        <PasswordField
          id="login-password"
          label="Password"
          value={form.password}
          onChange={handleChange}
          autoComplete="current-password"
        />

        <button type="submit" className="btn btn-primary btn-lg auth-submit">
          Sign in <ArrowRight aria-hidden="true" />
        </button>

        <p className="auth-switch">
          New to Samwaad? <Link to="/signup" state={location.state}>Create an account</Link>
        </p>
      </form>
    </AuthLayout>
  );
};

export default Login;
