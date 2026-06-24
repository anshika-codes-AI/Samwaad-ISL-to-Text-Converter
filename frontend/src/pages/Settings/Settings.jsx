import { useState } from "react";
import { getSettings, saveSettings, resetSettings } from "../../services/settingsService";
import "./Settings.css";

const Settings = () => {
  const [settings, setSettings] = useState(getSettings());
  const [saved, setSaved] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;

    setSettings((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : Number(value)
    }));

    setSaved(false);
  };

  const handleSave = () => {
    saveSettings(settings);
    setSaved(true);
  };

  const handleReset = () => {
    const defaults = resetSettings();
    setSettings(defaults);
    setSaved(true);
  };

  return (
    <div className="settings-page">
      <div className="settings-header">
        <p className="panel-kicker">Preferences</p>
        <h1>Settings</h1>
        <p>
          Customize recognition behavior, confidence rules, auto mode, and speech output.
        </p>
      </div>

      <div className="settings-grid">
        <div className="settings-card">
          <h3>Recognition</h3>

          <label>
            Confidence Threshold
            <input
              type="range"
              name="confidenceThreshold"
              min="0.3"
              max="0.95"
              step="0.05"
              value={settings.confidenceThreshold}
              onChange={handleChange}
            />
            <span>{Math.round(settings.confidenceThreshold * 100)}%</span>
          </label>

          <label>
            Recording Duration
            <input
              type="range"
              name="recordingDuration"
              min="2"
              max="6"
              step="1"
              value={settings.recordingDuration}
              onChange={handleChange}
            />
            <span>{settings.recordingDuration}s</span>
          </label>

          <label>
            Auto Mode Interval
            <input
              type="range"
              name="autoModeInterval"
              min="4"
              max="10"
              step="1"
              value={settings.autoModeInterval}
              onChange={handleChange}
            />
            <span>{settings.autoModeInterval}s</span>
          </label>
        </div>

        <div className="settings-card">
          <h3>Speech & Sessions</h3>

          <label>
            Speech Speed
            <input
              type="range"
              name="speechRate"
              min="0.6"
              max="1.5"
              step="0.1"
              value={settings.speechRate}
              onChange={handleChange}
            />
            <span>{settings.speechRate}x</span>
          </label>

          <label className="toggle-row">
            Auto Save Sessions
            <input
              type="checkbox"
              name="autoSaveSessions"
              checked={settings.autoSaveSessions}
              onChange={handleChange}
            />
          </label>
        </div>
      </div>

      <div className="settings-actions">
        <button onClick={handleSave}>Save Settings</button>
        <button onClick={handleReset} className="danger-btn">Reset</button>
      </div>

      {saved && <p className="settings-saved">Settings saved successfully.</p>}
    </div>
  );
};

export default Settings;