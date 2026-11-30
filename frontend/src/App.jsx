import { useState, useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ClaimsListPage from "./pages/ClaimsListPage.jsx";
import NewClaimPage from "./pages/NewClaimPage.jsx";
import ClaimDetailPage from "./pages/ClaimDetailPage.jsx";
import UsersPage from "./pages/UsersPage.jsx";

function PrivateRoute({ token, children }) {
  const currentToken = token || sessionStorage.getItem("token");
  if (!currentToken) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function AuthenticatedLayout({ token, onLogout }) {
  return (
    <PrivateRoute token={token}>
      <>
        <Navbar onLogout={onLogout} />
        <main className="page-content">
          <Routes>
            <Route path="/" element={<ClaimsListPage />} />
            <Route path="/claims" element={<Navigate to="/" replace />} />
            <Route path="/claims/new" element={<NewClaimPage />} />
            <Route path="/claims/:id" element={<ClaimDetailPage />} />
            <Route path="/users" element={<UsersPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </>
    </PrivateRoute>
  );
}

function AppRoutes() {
  const navigate = useNavigate();
  const [token, setToken] = useState(() => sessionStorage.getItem("token"));

  // Synchronize token state if updated
  useEffect(() => {
    const handleStorageChange = () => {
      setToken(sessionStorage.getItem("token"));
    };
    window.addEventListener("storage", handleStorageChange);
    return () => window.removeEventListener("storage", handleStorageChange);
  }, []);

  const handleLoginSuccess = () => {
    setToken(sessionStorage.getItem("token"));
  };

  const handleLogout = () => {
    // 1. Remove token and user from sessionStorage
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("user");
    sessionStorage.clear();

    // 2. Clear auth state so all protected components unmount and their state is purged
    setToken(null);

    // 3. Redirect to /login using replace: true so Back button doesn't return
    navigate("/login", { replace: true });
  };

  return (
    <Routes>
      <Route
        path="/login"
        element={
          token ? (
            <Navigate to="/" replace />
          ) : (
            <LoginPage onLoginSuccess={handleLoginSuccess} />
          )
        }
      />
      <Route
        path="/*"
        element={<AuthenticatedLayout token={token} onLogout={handleLogout} />}
      />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
