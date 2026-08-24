import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

const client = axios.create({
  baseURL: API_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

/**
 * Normalizes axios errors into a plain, UI-friendly shape so components
 * never have to reach into axios internals.
 */
function normalizeError(error) {
  if (error.response) {
    const detail = error.response.data?.detail;
    return {
      status: error.response.status,
      message: Array.isArray(detail)
        ? detail.map((d) => d.msg || JSON.stringify(d)).join("; ")
        : detail || "The server returned an error.",
    };
  }
  if (error.request) {
    return {
      status: 0,
      message:
        "Could not reach the analysis service. Check that the backend is running and try again.",
    };
  }
  return { status: -1, message: error.message || "Something went wrong." };
}

export async function getHealth() {
  try {
    const { data } = await client.get("/health");
    return data;
  } catch (e) {
    throw normalizeError(e);
  }
}

export async function analyzeJobPosting(payload) {
  try {
    const { data } = await client.post("/analyze", payload);
    return data;
  } catch (e) {
    throw normalizeError(e);
  }
}

export async function analyzeJobUrl(url) {
  try {
    const { data } = await client.post("/analyze/url", { url });
    return data;
  } catch (e) {
    throw normalizeError(e);
  }
}

export async function listPredictions({ limit = 50, offset = 0 } = {}) {
  try {
    const { data } = await client.get("/predictions", { params: { limit, offset } });
    return data;
  } catch (e) {
    throw normalizeError(e);
  }
}

export async function getPrediction(id) {
  try {
    const { data } = await client.get(`/predictions/${id}`);
    return data;
  } catch (e) {
    throw normalizeError(e);
  }
}

export async function deletePrediction(id) {
  try {
    await client.delete(`/predictions/${id}`);
  } catch (e) {
    throw normalizeError(e);
  }
}

export default client;
