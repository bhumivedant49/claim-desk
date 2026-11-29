import { Link, useNavigate } from "react-router-dom";

export default function Navbar() {
  const navigate = useNavigate();
  const user = JSON.parse(sessionStorage.getItem("user") || "null");

  function logout() {
    sessionStorage.clear();
    navigate("/login");
  }

  return (
    <nav className="navbar">
      <Link to="/" className="navbar-brand">ClaimDesk</Link>
      <div className="navbar-right">
        {user && (
          <span className="navbar-user">
            {user.name} &bull; <span className="role-badge">{user.role}</span>
          </span>
        )}
        <button className="btn btn-sm btn-outline" onClick={logout}>Logout</button>
      </div>
    </nav>
  );
}
