const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function predictVideo(videoBlob) {
  const formData = new FormData();
  formData.append("file", videoBlob, "recording.webm");

  const response = await fetch(`${API_URL}/predict-video`, {
    method: "POST",
    body: formData
  });

  if (!response.ok) {
    throw new Error("Backend prediction failed");
  }

  return await response.json();
}

// Languages the sentence builder can write in (matches backend/sentence.py). English is always included.
export const SENTENCE_LANGUAGES = [
  { code: "hi", name: "हिन्दी · Hindi", speech: "hi-IN" },
  { code: "bn", name: "বাংলা · Bengali", speech: "bn-IN" },
  { code: "mr", name: "मराठी · Marathi", speech: "mr-IN" },
  { code: "te", name: "తెలుగు · Telugu", speech: "te-IN" },
  { code: "ta", name: "தமிழ் · Tamil", speech: "ta-IN" },
  { code: "gu", name: "ગુજરાતી · Gujarati", speech: "gu-IN" },
  { code: "kn", name: "ಕನ್ನಡ · Kannada", speech: "kn-IN" },
  { code: "ml", name: "മലയാളം · Malayalam", speech: "ml-IN" },
  { code: "pa", name: "ਪੰਜਾਬੀ · Punjabi", speech: "pa-IN" },
  { code: "or", name: "ଓଡ଼ିଆ · Odia", speech: "or-IN" },
  { code: "ur", name: "اردو · Urdu", speech: "ur-IN" },
  { code: "en", name: "English only", speech: "en-IN" }
];

// Recognised words (e.g. ["I", "WATER", "WANT"]) -> { english, translation, language, alternatives, source }
export async function makeSentence(words, language = "hi") {
  const response = await fetch(`${API_URL}/make-sentence`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ words, language })
  });

  if (!response.ok) {
    throw new Error("Couldn't build a sentence");
  }

  return await response.json();
}

// Resolves to the backend's status object, or null if it can't be reached.
export async function checkHealth() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 4000);
    const response = await fetch(`${API_URL}/`, { signal: controller.signal });
    clearTimeout(timer);
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}
