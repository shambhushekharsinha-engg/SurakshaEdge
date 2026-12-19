/**
 * SurakshaEdge Runtime Frontend Configuration (Phase 2.3A)
 *
 * No secrets or service-role keys may ever be placed here.
 * Production Vercel builds may override window.__SURAKSHA_CONFIG__ before
 * this script loads, or leave values blank to use same-origin local defaults.
 */
(function (global) {
  "use strict";

  const injected = global.__SURAKSHA_CONFIG__ || {};
  const isLocal =
    global.location &&
    (global.location.hostname === "localhost" ||
      global.location.hostname === "127.0.0.1");

  const defaultApiBase = isLocal ? global.location.origin : "";
  const defaultWsUrl = isLocal
    ? (global.location.protocol === "https:" ? "wss://" : "ws://") +
      global.location.host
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
        return { ok: false, reason: `invalid_protocol:${parsed.protocol}` };
      }
      return { ok: true, reason: null };
    } catch (_err) {
      return { ok: false, reason: "malformed_url" };
    }
  }

  const allowedHttp = isLocal ? ["http:", "https:"] : ["https:"];
  const allowedWs = isLocal ? ["ws:", "wss:"] : ["wss:"];

  const validation = {
    API_BASE_URL: validateUrl(apiBaseUrl, allowedHttp),
    WS_URL: validateUrl(wsUrl, allowedWs),
    SUPABASE_URL: supabaseUrl
      ? validateUrl(supabaseUrl, ["https:"])
      : { ok: true, reason: "optional_unset" },
  };

  global.SURAKSHA_CONFIG = Object.freeze({
    API_BASE_URL: apiBaseUrl,
    WS_URL: wsUrl,
    SUPABASE_URL: supabaseUrl,
    SUPABASE_ANON_KEY: supabaseAnonKey,
    IS_LOCAL: Boolean(isLocal),
    VALIDATION: validation,
  });
})(typeof window !== "undefined" ? window : globalThis);
