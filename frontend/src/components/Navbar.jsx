import { Link, useNavigate } from "react-router-dom";
import ThemeToggle from "./ThemeToggle.jsx";

export default function Navbar({ onLogout }) {
  const navigate = useNavigate();
  const token = sessionStorage.getItem("token");
  const user = JSON.parse(sessionStorage.getItem("user") || "null");

  // Only render Navbar and Logout button when user is logged in
  if (!token) {
    return null;
  }

  function handleLogout() {
    if (onLogout) {
      onLogout();
    } else {
      sessionStorage.removeItem("token");
      sessionStorage.removeItem("user");
      sessionStorage.clear();
      navigate("/login", { replace: true });
    }
  }

  return (
    <header className="navbar">
      <div style={{ display: "flex", alignItems: "center", gap: "1.25rem" }}>
        <Link to="/" className="navbar-brand">ClaimDesk</Link>
        {user?.role === "ADMIN" && (
          <Link
            to="/users"
            style={{
              color: "var(--color-text)",
              textDecoration: "none",
              fontSize: "0.88rem",
              fontWeight: 600,
              padding: "4px 8px",
              borderRadius: "4px",
              background: "var(--color-surface)",
              border: "1px solid var(--color-border)",
            }}
          >
            Manage Users
          </Link>
        )}
      </div>
      <div className="navbar-right">
        {user && (
          <span className="navbar-user">
            <span className="user-name">{user.name}</span>
            <span className="navbar-bullet">&bull;</span>
            <span className="role-badge">{user.role}</span>
          </span>
        )}
        <ThemeToggle />
        <button
          type="button"
          className="btn-logout"
          onClick={handleLogout}
          aria-label="Log out of ClaimDesk"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
