// SurakshaEdge — Vercel Runtime Config Injection Example (Phase 2.6A)
// Copy/generate into dashboard/config.local.js (or inject via build step) ONLY
// with PUBLIC values. Never put service-role keys, DB passwords, or tokens here.
window.__SURAKSHA_CONFIG__ = {
  API_BASE_URL: "https://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>",
  WS_URL: "wss://<YOUR_ASSIGNED_NGROK_FREE_DEV_DOMAIN>",
  SUPABASE_URL: "https://<YOUR_PROJECT_REF>.supabase.co",
  SUPABASE_ANON_KEY: "<YOUR_SUPABASE_PUBLISHABLE_KEY>",
};
