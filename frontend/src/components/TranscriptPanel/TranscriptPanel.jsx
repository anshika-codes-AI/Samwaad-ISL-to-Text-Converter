import Card from "../Card/Card";
import "./TranscriptPanel.css";

const TranscriptPanel = ({
  transcript = [],
  history = [],
  onClear,
  onCopy,
  onSpeak,
  onExport,
  onSave
}) => {
  const sentence = transcript.length
    ? transcript.join(" ")
    : "Your translated sentence will appear here...";

  return (
    <Card className="transcript-panel">
      <div className="transcript-header">
        <div>
          <p className="panel-kicker">Live Transcript</p>
          <h3>Sentence Builder</h3>
        </div>
      </div>

      <div className="transcript-box">
        {sentence}
      </div>

      <div className="history-box">
        <p className="history-title">Recent Predictions</p>

        <div className="history-list">
          {history.length === 0 ? (
            <span className="history-empty">No predictions yet</span>
          ) : (
            history.slice(0, 5).map((item, index) => (
              <div className="history-item" key={index}>
                <span>{item.word}</span>
                <small>
                  {Math.round(item.confidence * 100)}% · {item.time}
                </small>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="transcript-actions">
        <button onClick={onCopy}>Copy</button>
        <button onClick={onSpeak}>Speak</button>
        <button onClick={onExport}>Export</button>
        <button onClick={onSave}>Save</button>
        <button onClick={onClear} className="danger-btn">Clear</button>
      </div>
    </Card>
  );
};

export default TranscriptPanel;