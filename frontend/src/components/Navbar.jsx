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
      <Link to="/" className="navbar-brand">ClaimDesk</Link>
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
