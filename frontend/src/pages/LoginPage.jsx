import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";

const SEED_USERS = [
  { label: "Priya Nair (Employee)", email: "priya@claimdesk.test" },
  { label: "Arjun Menon (Employee)", email: "arjun@claimdesk.test" },
  { label: "Kabir Joshi (Employee)", email: "kabir@claimdesk.test" },
  { label: "Neha Iyer (Manager)", email: "neha@claimdesk.test" },
  { label: "Rohan Das (Manager)", email: "rohan@claimdesk.test" },
  { label: "Meera Pillai (Finance)", email: "meera@claimdesk.test" },
  { label: "Asha Kapoor (Admin)", email: "asha@claimdesk.test" },
];

export default function LoginPage({ onLoginSuccess }) {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem("claimdesk_theme") || "light";
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("claimdesk_theme", theme);
  }, [theme]);

  function toggleTheme() {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  }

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

  function quickLogin(seedEmail) {
    setEmail(seedEmail);
    setPassword("Demo@12345");
  }

  return (
    <div className="login-container">
      <button
        type="button"
        className="btn-theme-toggle login-theme-btn"
        onClick={toggleTheme}
        aria-label={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
        title={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
      >
        {theme === "dark" ? "☀️ Light" : "🌙 Dark"}
      </button>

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
              required
            />
          </label>
          <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
            {loading ? "Signing in…" : "Sign In"}
          </button>
        </form>

        <div className="quick-login">
          <p>Quick login (demo password: Demo@12345)</p>
          <div className="quick-login-grid">
            {SEED_USERS.map((u) => (
              <button
                key={u.email}
                className="btn btn-outline btn-sm"
                onClick={() => quickLogin(u.email)}
                type="button"
              >
                {u.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
