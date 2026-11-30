import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";

export default function LoginPage({ onLoginSuccess }) {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    const { data, error: err } = await api.post("/auth/login", { email, password });
    setLoading(false);
    if (err) { setError(err); return; }
    sessionStorage.setItem("token", data.access_token);
    sessionStorage.setItem("user", JSON.stringify(data.user));
    if (onLoginSuccess) {
      onLoginSuccess();
    }
    navigate("/", { replace: true });
  }

  return (
    <div className="login-container">
      <ThemeToggle className="login-theme-toggle" />

      <div className="login-card">
        <h1 className="login-title">ClaimDesk</h1>
        <p className="login-subtitle">Expense Claims Management</p>

        <ErrorBanner error={error} onDismiss={() => setError(null)} />

        <form onSubmit={handleLogin} className="login-form">
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. priya@claimdesk.test"
              required
              autoFocus
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </label>
          <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
            {loading ? "Signing in…" : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
