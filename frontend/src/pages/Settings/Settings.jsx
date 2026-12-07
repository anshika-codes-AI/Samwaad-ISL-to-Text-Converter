import { useState } from "react";
import { Gauge, Mic2, RotateCcw, Save, Timer, Volume2 } from "lucide-react";
import { getSettings, saveSettings, resetSettings } from "../../services/settingsService";
import { toast } from "../../services/toastService";
import "./Settings.css";

const Slider = ({ id, label, help, value, min, max, step, format, onChange }) => {
  const pct = ((value - min) / (max - min)) * 100;
  return (
    <div className="setting">
      <div className="setting-top">
        <label htmlFor={id}>{label}</label>
        <output htmlFor={id}>{format(value)}</output>
      </div>
      <input
        id={id}
        name={id}
        type="range"
        className="slider"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={onChange}
        style={{ "--pct": `${pct}%` }}
      />
      <p className="setting-help">{help}</p>
    </div>
  );
};

const Settings = () => {
  const [settings, setSettings] = useState(getSettings);
  const [dirty, setDirty] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSettings((prev) => ({ ...prev, [name]: type === "checkbox" ? checked : Number(value) }));
    setDirty(true);
  };

  const handleSave = () => {
    saveSettings(settings);
    setDirty(false);
    toast.success("Settings saved");
  };

  const handleReset = () => {
    setSettings(resetSettings());
    setDirty(false);
    toast("Settings reset to defaults");
  };

  const testVoice = () => {
    const utterance = new SpeechSynthesisUtterance("Hello, my name is Samwaad");
    utterance.lang = "en-IN";
    utterance.rate = settings.speechRate;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  return (
    <main className="page">
      <div className="container settings">
        <header className="page-header">
          <div>
            <span className="eyebrow">Settings</span>
            <h1>Tune the translator</h1>
            <p>Changes apply the next time you open the translator.</p>
          </div>
        </header>

        <section className="settings-group card" aria-labelledby="sg-recognition">
          <div className="group-head">
            <span className="group-icon"><Gauge aria-hidden="true" /></span>
            <div>
              <h2 id="sg-recognition">Recognition</h2>
              <p>How strict Samwaad is before adding a word.</p>
            </div>
          </div>

          <Slider
            id="confidenceThreshold"
            label="Auto-add threshold"
            help="Words below this confidence aren't added automatically; you can still pick them from the suggestions."
            value={settings.confidenceThreshold}
            min={0.3}
            max={0.95}
            step={0.05}
            format={(v) => `${Math.round(v * 100)}%`}
            onChange={handleChange}
          />
        </section>

        <section className="settings-group card" aria-labelledby="sg-capture">
          <div className="group-head">
            <span className="group-icon"><Timer aria-hidden="true" /></span>
            <div>
              <h2 id="sg-capture">Capture</h2>
              <p>How long each clip is and how often auto mode records.</p>
            </div>
          </div>

          <Slider
            id="recordingDuration"
            label="Clip length"
            help="Long enough for one complete sign. Most signs take 2–3 seconds."
            value={settings.recordingDuration}
            min={2}
            max={6}
            step={1}
            format={(v) => `${v} s`}
            onChange={handleChange}
          />

          <Slider
            id="autoModeInterval"
            label="Auto mode pause"
            help="Time between the end of one result and the next recording."
            value={settings.autoModeInterval}
            min={2}
            max={10}
            step={1}
            format={(v) => `${v} s`}
            onChange={handleChange}
          />
        </section>

        <section className="settings-group card" aria-labelledby="sg-speech">
          <div className="group-head">
            <span className="group-icon"><Mic2 aria-hidden="true" /></span>
            <div>
              <h2 id="sg-speech">Speech &amp; sessions</h2>
              <p>Reading transcripts aloud and keeping them.</p>
            </div>
          </div>

          <Slider
            id="speechRate"
            label="Speaking speed"
            help="How fast transcripts are read aloud."
            value={settings.speechRate}
            min={0.6}
            max={1.5}
            step={0.1}
            format={(v) => `${v.toFixed(1)}×`}
            onChange={handleChange}
          />
          <button className="btn btn-secondary btn-sm voice-test" onClick={testVoice}>
            <Volume2 aria-hidden="true" /> Test voice
          </button>

          <label className="setting setting-toggle">
            <span>
              <strong>Save sessions automatically</strong>
              <span className="setting-help">Keep the transcript in History when you leave the translator.</span>
            </span>
            <input
              type="checkbox"
              className="toggle-input"
              name="autoSaveSessions"
              checked={settings.autoSaveSessions}
              onChange={handleChange}
            />
            <span className="switch" aria-hidden="true" />
          </label>
        </section>

        <div className={`save-bar ${dirty ? "is-dirty" : ""}`}>
          <span className="save-status">{dirty ? "You have unsaved changes" : "All changes saved"}</span>
          <div className="save-actions">
            <button className="btn btn-ghost" onClick={handleReset}>
              <RotateCcw aria-hidden="true" /> Reset
            </button>
            <button className="btn btn-primary" onClick={handleSave} disabled={!dirty}>
              <Save aria-hidden="true" /> Save changes
            </button>
          </div>
        </div>
      </div>
    </main>
  );
};

export default Settings;
