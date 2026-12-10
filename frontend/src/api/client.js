const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const TOKEN_STORAGE_KEY = "documind_access_token";

let unauthorizedHandler = null;

/**
 * Register a callback invoked whenever a protected API call receives HTTP 401.
 */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseErrorMessage(response) {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail
        .map((item) => item?.msg || "Validation error")
        .join(", ");
    }
    if (typeof data?.message === "string") {
      return data.message;
    }
  } catch {
    // Response body is not JSON; fall through to HTTP status text.
  }
  return `Request failed with status ${response.status}`;
}

async function request(path, { method = "GET", body, token, isFormData = false, auth = true } = {}) {
  const headers = {};
  if (!isFormData && body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  const activeToken = token ?? (auth ? getStoredToken() : null);
  if (auth && activeToken) {
    headers.Authorization = `Bearer ${activeToken}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: isFormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      "Unable to connect to the DocuMind backend server. Please verify it is running.",
      0
    );
  }

  if (!response.ok) {
    const message = await parseErrorMessage(response);
    if (response.status === 401 && auth && unauthorizedHandler) {
      unauthorizedHandler("Your session has expired or is invalid. Please log in again.");
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export function fetchHealthStatus() {
  return request("/api/health", { auth: false });
}

export function registerUser({ name, email, password }) {
  return request("/api/auth/register", {
    method: "POST",
    body: { name, email, password },
    auth: false,
  });
}

export function loginUser({ email, password }) {
  return request("/api/auth/login", {
    method: "POST",
    body: { email, password },
    auth: false,
  });
}

export function fetchCurrentUser(token) {
  return request("/api/auth/me", {
    method: "GET",
    token,
    auth: true,
  });
}

export function fetchDocuments() {
  return request("/api/documents", {
    method: "GET",
    auth: true,
  });
}

export function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);

  return request("/api/documents/upload", {
    method: "POST",
    body: formData,
    isFormData: true,
    auth: true,
  });
}

export function deleteDocument(documentId) {
  return request(`/api/documents/${encodeURIComponent(documentId)}`, {
    method: "DELETE",
    auth: true,
  });
}

export function askQuestion({ question, top_k } = {}) {
  const payload = { question };
  if (top_k !== undefined && top_k !== null) {
    payload.top_k = top_k;
  }

  return request("/api/qa/ask", {
    method: "POST",
    body: payload,
    auth: true,
  });
}
