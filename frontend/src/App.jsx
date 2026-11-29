import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ClaimsListPage from "./pages/ClaimsListPage.jsx";
import NewClaimPage from "./pages/NewClaimPage.jsx";
import ClaimDetailPage from "./pages/ClaimDetailPage.jsx";

function PrivateRoute({ children }) {
  const token = sessionStorage.getItem("token");
  return token ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/*"
          element={
            <PrivateRoute>
              <>
                <Navbar />
                <main className="page-content">
                  <Routes>
                    <Route path="/" element={<ClaimsListPage />} />
                    <Route path="/claims/new" element={<NewClaimPage />} />
                    <Route path="/claims/:id" element={<ClaimDetailPage />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                  </Routes>
                </main>
              </>
            </PrivateRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
