const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "")

async function post(path, options) {
  const response = await fetch(API_BASE + path, {method: "POST", ...options})
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(typeof body?.detail === "string" ? body.detail : "The request failed. Please try again.")
  }
  return response.json()
}

export function analyzeResume(file, jobDescription, signal) {
  const body = new FormData()
  body.append("file", file)
  body.append("job_description", jobDescription)
  return post("/analyze", {body, signal})
}

export function fetchRecommendations(context, signal) {
  return post("/recommendations", {
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(context),
    signal,
  })
}
