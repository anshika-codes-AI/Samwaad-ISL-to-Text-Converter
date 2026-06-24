const API_URL = "http://127.0.0.1:8000";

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