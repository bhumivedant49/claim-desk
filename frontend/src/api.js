/**
 * Thin fetch wrapper.
 * - Automatically adds the Authorization header when a token is stored.
 * - On 401 (except on /auth/login), clears session storage and redirects to /login.
 * - Always returns { data, error } — never throws.
 *   error shape: { status, statusText, code, message, details }
 */

const BASE = "/api";

function getToken() {
  return sessionStorage.getItem("token");
}

function getHttpStatusText(status) {
  switch (status) {
    case 400: return "Bad Request";
    case 401: return "Unauthorized";
    case 403: return "Forbidden";
    case 404: return "Not Found";
    case 409: return "Conflict";
    case 422: return "Unprocessable Entity";
    case 500: return "Internal Server Error";
    case 503: return "Service Unavailable";
    default: return status ? `HTTP ${status}` : "Error";
  }
}

async function request(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (networkErr) {
    return {
      data: null,
      error: {
        status: 0,
        statusText: "Network Error",
        code: "NETWORK_ERROR",
        message: "Cannot reach the server. Please check your connection or server status.",
      },
    };
  }

  // On 401 for authenticated endpoints, clear session and redirect to /login
  if (res.status === 401 && path !== "/auth/login") {
    sessionStorage.clear();
    window.location.href = "/login";
    return {
      data: null,
      error: {
        status: 401,
        statusText: "Unauthorized",
        code: "UNAUTHORIZED",
        message: "Session expired. Please log in again.",
      },
    };
  }

  let payload = null;
  try {
    payload = await res.json();
  } catch {
    // Non-JSON or empty response
  }

  if (!res.ok) {
    const err = payload?.error || {};
    return {
      data: null,
      error: {
        status: res.status,
        statusText: res.statusText || getHttpStatusText(res.status),
        code: err.code || `HTTP_${res.status}`,
        message: err.message || `${getHttpStatusText(res.status)} (${res.status})`,
        details: err.details,
      },
    };
  }

  return { data: payload, error: null };
}

export const api = {
  get:    (path)        => request("GET",    path),
  post:   (path, body)  => request("POST",   path, body),
  patch:  (path, body)  => request("PATCH",  path, body),
  delete: (path)        => request("DELETE", path),
};
