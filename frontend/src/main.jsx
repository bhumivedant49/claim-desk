import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

// Initialize theme from storage (defaults to light theme)
const initialTheme = localStorage.getItem("claimdesk_theme") || "light";
document.documentElement.setAttribute("data-theme", initialTheme);

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);
