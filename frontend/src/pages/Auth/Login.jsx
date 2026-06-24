import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { loginUser } from "../../services/authService";
import "./Auth.css";

const Login = () => {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    email: "",
    password: ""
  });

  const [error, setError] = useState("");

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();

    const result = loginUser(form);

    if (!result.success) {
      setError(result.message);
      return;
    }

    navigate("/recognition");
  };

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <p className="panel-kicker">Welcome Back</p>

        <h1>Sign In</h1>

        <p className="auth-subtitle">
          Continue your Samwaad journey.
        </p>

        {error && (
          <div className="auth-error">
            {error}
          </div>
        )}

        <input
          type="email"
          name="email"
          placeholder="Email Address"
          value={form.email}
          onChange={handleChange}
          required
        />

        <input
          type="password"
          name="password"
          placeholder="Password"
          value={form.password}
          onChange={handleChange}
          required
        />

        <button type="submit">
          Sign In
        </button>

        <p className="auth-switch">
          New here?{" "}
          <Link to="/signup">
            Create Account
          </Link>
        </p>
      </form>
    </div>
  );
};

export default Login;