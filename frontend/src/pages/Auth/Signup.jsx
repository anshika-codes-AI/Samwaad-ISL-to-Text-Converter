import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle, ArrowRight } from "lucide-react";
import { signupUser } from "../../services/authService";
import AuthLayout from "./AuthLayout";
import PasswordField from "./PasswordField";

const Signup = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from;
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setError("");
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const result = signupUser({ ...form, name: form.name.trim() });
    if (!result.success) {
      setError(result.message);
      return;
    }
    navigate(from?.pathname || "/recognition", { replace: true, state: from?.state });
  };

  return (
    <AuthLayout>
      <form className="auth-form" onSubmit={handleSubmit}>
        <span className="eyebrow">Create account</span>
        <h1>Join Samwaad</h1>
        <p className="auth-sub">Save your transcripts and pick up where you left off.</p>

        {error && (
          <div className="auth-error" role="alert">
            <AlertCircle aria-hidden="true" /> {error}
          </div>
        )}

        <div className="field">
          <label htmlFor="signup-name">Name</label>
          <input
            id="signup-name"
            name="name"
            className="input"
            value={form.name}
            onChange={handleChange}
            autoComplete="name"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="signup-email">Email</label>
          <input
            id="signup-email"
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
          id="signup-password"
          label="Password"
          value={form.password}
          onChange={handleChange}
          autoComplete="new-password"
          minLength={6}
        />
        <p className="field-hint">At least 6 characters.</p>

        <button type="submit" className="btn btn-primary btn-lg auth-submit">
          Create account <ArrowRight aria-hidden="true" />
        </button>

        <p className="auth-switch">
          Already have an account? <Link to="/login" state={location.state}>Sign in</Link>
        </p>
      </form>
    </AuthLayout>
  );
};

export default Signup;
