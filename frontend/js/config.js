/* Deployment setting.
   * Served by the backend (python app.py): leave empty, the API is on the same origin.
   * Opened from another static server (Live Server, file://) while developing locally: the API is assumed at 127.0.0.1:5000.
   * Deployed separately: set the backend URL, e.g. window.SAHULAT_API_BASE = "https://sahulat-api.example.com"; */
window.SAHULAT_API_BASE = window.SAHULAT_API_BASE || "";
(() => {
  const h = location.hostname, local = h === "localhost" || h === "127.0.0.1" || h === "";
  if (!window.SAHULAT_API_BASE && local && (location.protocol === "file:" || (location.port && location.port !== "5000"))) {
    window.SAHULAT_API_BASE = "http://127.0.0.1:5000";
  }
})();
