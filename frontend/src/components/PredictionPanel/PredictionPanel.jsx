import { AlertTriangle, Hand, RotateCcw, WifiOff } from "lucide-react";
import { displayWord } from "../../data/dictionaryData";
import "./PredictionPanel.css";

const confidenceLevel = (value, threshold) => {
  if (value >= threshold) return "high";
  if (value >= 0.3) return "mid";
  return "low";
};

const PredictionPanel = ({ result, threshold, onSuggestionSelect }) => {
  let body;

  if (!result) {
    body = (
      <div className="result-empty">
        <span className="result-empty-icon"><Hand aria-hidden="true" /></span>
        <p>Capture a sign and the word will appear here.</p>
      </div>
    );
  } else if (result.status === "error") {
    body = (
      <div className="result-problem">
        <WifiOff aria-hidden="true" />
        <div>
          <strong>Couldn't translate that clip</strong>
          <p>Check that the backend is running, then try again.</p>
        </div>
      </div>
    );
  } else {
    const unsure = result.prediction === "PLEASE_REPEAT";
    const percent = Math.round(result.confidence * 100);
    const level = confidenceLevel(result.confidence, threshold);
    const alternatives = (result.top3 || []).filter((s) => unsure || s.label !== result.prediction);

    body = (
      <>
        {unsure ? (
          <div className="result-unsure">
            <AlertTriangle aria-hidden="true" />
            <div>
              <strong>Not sure about that one</strong>
              <p>Try signing again, a little slower and fully in frame.</p>
            </div>
          </div>
        ) : (
          <p className="result-word pop-in" key={result.id}>{displayWord(result.prediction)}</p>
        )}

        <div className={`confidence conf-${level}`}>
          <div className="confidence-head">
            <span>Confidence</span>
            <strong>{percent}%</strong>
          </div>
          <div
            className="confidence-bar"
            role="meter"
            aria-label="Confidence"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
          >
            <i style={{ width: `${percent}%` }} />
            <span className="confidence-mark" style={{ left: `${threshold * 100}%` }} title="Your auto-add threshold" />
          </div>
          {!unsure && level !== "high" && (
            <p className="confidence-note">Below your threshold, so it wasn't added. Tap a word below to add it.</p>
          )}
        </div>

        {alternatives.length > 0 && (
          <div className="suggestions">
            <span className="suggestions-title">{unsure ? "Best guesses" : "Did you mean"}</span>
            <div className="suggestions-list">
              {alternatives.map((s) => (
                <button key={s.label} className="suggestion" onClick={() => onSuggestionSelect(s.label)}>
                  {displayWord(s.label)}
                  <small>{Math.round(s.confidence * 100)}%</small>
                </button>
              ))}
              {!unsure && level !== "high" && (
                <button className="suggestion suggestion-main" onClick={() => onSuggestionSelect(result.prediction)}>
                  <RotateCcw aria-hidden="true" /> Add “{displayWord(result.prediction)}”
                </button>
              )}
            </div>
          </div>
        )}
      </>
    );
  }

  return (
    <section className="result card" aria-labelledby="result-title" aria-live="polite">
      <span id="result-title" className="eyebrow">Recognised sign</span>
      {body}
    </section>
  );
};

export default PredictionPanel;
