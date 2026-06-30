/**
 * Tiny fetch wrapper used by every page. Centralizing this means error
 * handling (network failures, non-2xx responses, the app's JSON error
 * envelope) is consistent everywhere instead of re-implemented per page.
 */
const Api = (() => {
  async function request(path, options = {}) {
    let response;
    try {
      response = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...options,
      });
    } catch (networkErr) {
      throw new ApiError("Could not reach the server. Check your connection and try again.", 0, null);
    }

    let body = null;
    const text = await response.text();
    if (text) {
      try {
        body = JSON.parse(text);
      } catch (_) {
        body = null;
      }
    }

    if (!response.ok) {
      const detail = extractDetail(body);
      throw new ApiError(detail || `Request failed (${response.status}).`, response.status, body);
    }

    return body;
  }

  function extractDetail(body) {
    if (!body) return null;
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((d) => d.msg || JSON.stringify(d)).join(" ");
    }
    if (typeof body.detail === "object" && body.detail) {
      return JSON.stringify(body.detail);
    }
    return null;
  }

  class ApiError extends Error {
    constructor(message, status, body) {
      super(message);
      this.status = status;
      this.body = body;
    }
  }

  return {
    get: (path) => request(path, { method: "GET" }),
    post: (path, data) => request(path, { method: "POST", body: JSON.stringify(data) }),
    ApiError,
  };
})();

/** Simple sessionStorage-backed store so data survives navigation between
 * /recommend -> /results -> /compare without needing a backend session. */
const Store = {
  set(key, value) {
    try { sessionStorage.setItem(key, JSON.stringify(value)); } catch (_) {}
  },
  get(key) {
    try {
      const raw = sessionStorage.getItem(key);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  },
};
