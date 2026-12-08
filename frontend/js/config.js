/* Deployment setting.
   * Served by the backend (python app.py): leave PROD_API empty, the API is on the same origin.
   * Local development from another static server (Live Server, file://): the API is assumed at 127.0.0.1:5000.
   * Deployed separately (frontend on Vercel, backend on Railway): put the backend URL in PROD_API below,
     e.g. const PROD_API = "https://sahulat-api.up.railway.app";   (no trailing slash) */
const PROD_API = "https://sahulatconcierge-production.up.railway.app";

window.SAHULAT_API_BASE = window.SAHULAT_API_BASE || PROD_API;
(() => {
  const h = location.hostname, local = h === "localhost" || h === "127.0.0.1" || h === "";
  if (!window.SAHULAT_API_BASE && local && (location.protocol === "file:" || (location.port && location.port !== "5000"))) {
    window.SAHULAT_API_BASE = "http://127.0.0.1:5000";
  }
})();
