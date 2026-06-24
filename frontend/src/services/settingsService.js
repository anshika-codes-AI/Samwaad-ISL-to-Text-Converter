const SETTINGS_KEY = "samwaad_settings";

const defaultSettings = {
  confidenceThreshold: 0.75,
  recordingDuration: 3,
  autoModeInterval: 5,
  speechRate: 1,
  autoSaveSessions: false
};

export function getSettings() {
  const settings = localStorage.getItem(SETTINGS_KEY);
  return settings ? JSON.parse(settings) : defaultSettings;
}

export function saveSettings(settings) {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
}

export function resetSettings() {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(defaultSettings));
  return defaultSettings;
}