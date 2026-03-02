/**
 * services/api.js
 *
 * Centralised Axios instance for all backend communication.
 *
 * Responsibilities:
 *   - Define the single baseURL for the Flask API.
 *   - Export a pre-configured axios instance for use across the app.
 *
 * Prohibited:
 *   - No business logic.
 *   - No UI logic.
 *   - No state management.
 *   - No hardcoded request bodies.
 */

import axios from "axios";

const api = axios.create({
    baseURL: "http://localhost:5000/api",
});

export default api;
