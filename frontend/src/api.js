export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8001";

const TOKEN_KEY = "pdftalks_token";

export const getToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
};

export const setToken = (token) => {
  try {
    localStorage.setItem(TOKEN_KEY, token);
  } catch {
    /* storage unavailable */
  }
};

export const clearToken = () => {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage unavailable */
  }
};

let onUnauthorized = () => {};

export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler;
};

// fetch() that automatically sends the login token
export async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();

  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });

  // an expired or invalid token logs the user out
  if (response.status === 401 && token) onUnauthorized();

  return response;
}

export const readError = async (response, fallback) => {
  try {
    const data = await response.json();

    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail[0]?.msg) {
      return data.detail[0].msg;
    }
  } catch {
    /* response had no JSON body */
  }

  return fallback;
};

export const describeError = (err, fallback) =>
  err instanceof TypeError
    ? "Cannot reach the backend. Is the server running?"
    : err.message || fallback;