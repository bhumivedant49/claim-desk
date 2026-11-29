/**
 * Thin fetch wrapper.
 * - Automatically adds the Authorization header when a token is stored.
 * - On 401, clears session storage and redirects to /login.
 * - Always returns { data, error } — never throws.
 *   error shape: { code, message, details } mirroring the API's error.code
 */

const BASE = "/api";

function getToken() {
  return sessionStorage.getItem("token");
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
    return { data: null, error: { code: "NETWORK_ERROR", message: "Network error – is the server running?" } };
  }

  if (res.status === 401) {
    sessionStorage.clear();
    window.location.href = "/login";
    return { data: null, error: { code: "UNAUTHORIZED", message: "Session expired. Please log in again." } };
  }

  let payload;
  try {
    payload = await res.json();
  } catch {
    return { data: null, error: { code: "PARSE_ERROR", message: "Unexpected server response." } };
  }

  if (!res.ok) {
    const err = payload?.error || { code: "HTTP_ERROR", message: `HTTP ${res.status}` };
    return { data: null, error: err };
  }

  return { data: payload, error: null };
}

export const api = {
  get:    (path)        => request("GET",    path),
  post:   (path, body)  => request("POST",   path, body),
  patch:  (path, body)  => request("PATCH",  path, body),
  delete: (path)        => request("DELETE", path),
};
