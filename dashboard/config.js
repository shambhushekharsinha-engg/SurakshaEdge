/**
 * SurakshaEdge Runtime Frontend Configuration (Phase 2.3A / 2.4B)
 *
 * No secrets or service-role keys may ever be placed here.
 * Production Vercel builds may inject window.__SURAKSHA_CONFIG__ before
 * this script loads. Local development defaults to same-origin.
 * On deployed HTTPS origins without API_BASE_URL/WS_URL, reports
 * CONNECTION_STATE = "BACKEND_NOT_CONFIGURED" (never falls back to localhost).
 */
(function (global) {
  "use strict";

  const injected = global.__SURAKSHA_CONFIG__ || {};
  const loc = global.location || {};
  const hostname = String(loc.hostname || "");
  const pageProtocol = String(loc.protocol || "http:");
  const isLocal = hostname === "localhost" || hostname === "127.0.0.1";
  const isHttpsPage = pageProtocol === "https:";

  const defaultApiBase = isLocal && loc.origin ? loc.origin : "";
  const defaultWsUrl =
    isLocal && loc.host
      ? (isHttpsPage ? "wss://" : "ws://") + loc.host
      : "";

  const apiBaseUrl = String(injected.API_BASE_URL || defaultApiBase).replace(
    /\/+$/,
    ""
  );
  const wsUrl = String(injected.WS_URL || defaultWsUrl).replace(/\/+$/, "");
  const supabaseUrl = String(injected.SUPABASE_URL || "").replace(/\/+$/, "");
  const supabaseAnonKey = String(injected.SUPABASE_ANON_KEY || "");

  function validateUrl(value, allowedProtocols) {
    if (!value) return { ok: false, reason: "missing" };
    try {
      const parsed = new URL(value);
      if (!allowedProtocols.includes(parsed.protocol)) {
        return { ok: false, reason: "invalid_protocol:" + parsed.protocol };
      }
      return { ok: true, reason: null };
    } catch (_err) {
      return { ok: false, reason: "malformed_url" };
    }
  }

  const allowedHttp = isHttpsPage ? ["https:"] : ["http:", "https:"];
  const allowedWs = isHttpsPage ? ["wss:"] : ["ws:", "wss:"];

  const validation = {
    API_BASE_URL: validateUrl(apiBaseUrl, allowedHttp),
    WS_URL: validateUrl(wsUrl, allowedWs),
    SUPABASE_URL: supabaseUrl
      ? validateUrl(supabaseUrl, ["https:"])
      : { ok: true, reason: "optional_unset" },
  };

  let connectionState = "CONFIGURED";
  if (!apiBaseUrl || !wsUrl) {
    connectionState = "BACKEND_NOT_CONFIGURED";
  } else if (!validation.API_BASE_URL.ok || !validation.WS_URL.ok) {
    connectionState = "INVALID_CONFIG";
  } else if (isLocal && !injected.API_BASE_URL) {
    connectionState = "LOCAL_DEFAULT";
  }

  function isValidNgrokDevUrl(value) {
    if (!value) return false;
    try {
      const parsed = new URL(String(value));
      if (parsed.protocol !== "https:") return false;
      const host = parsed.hostname.toLowerCase();
      return (
        host === "ngrok-free.app" ||
        host.endsWith(".ngrok-free.app") ||
        host === "ngrok-free.dev" ||
        host.endsWith(".ngrok-free.dev")
      );
    } catch (_err) {
      return false;
    }
  }

  function resolveApiUrl(path) {
    const cleanPath = String(path || "").startsWith("/")
      ? String(path)
      : "/" + String(path || "");
    if (!apiBaseUrl || !validation.API_BASE_URL.ok) return null;
    return apiBaseUrl + cleanPath;
  }

  function resolveWsUrl(path) {
    const cleanPath = String(path || "").startsWith("/")
      ? String(path)
      : "/" + String(path || "");
    if (!wsUrl || !validation.WS_URL.ok) return null;
    return wsUrl + cleanPath;
  }

  global.SURAKSHA_CONFIG = Object.freeze({
    API_BASE_URL: apiBaseUrl,
    WS_URL: wsUrl,
    SUPABASE_URL: supabaseUrl,
    SUPABASE_ANON_KEY: supabaseAnonKey,
    IS_LOCAL: Boolean(isLocal),
    CONNECTION_STATE: connectionState,
    VALIDATION: validation,
    resolveApiUrl: resolveApiUrl,
    resolveWsUrl: resolveWsUrl,
    isValidNgrokDevUrl: isValidNgrokDevUrl,
  });
})(typeof window !== "undefined" ? window : globalThis);
