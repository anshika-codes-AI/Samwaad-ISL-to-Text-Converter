import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Copy, History as HistoryIcon, Trash2, Volume2 } from "lucide-react";
import { getSessions, deleteSession, clearSessions } from "../../services/SessionService";
import { getSettings } from "../../services/settingsService";
import { toast } from "../../services/toastService";
import { displayWord } from "../../data/dictionaryData";
import "./History.css";

const pretty = (transcript) => transcript.split(" ").map(displayWord).join(" ");

const History = () => {
  const [sessions, setSessions] = useState([]);
  const [confirmClear, setConfirmClear] = useState(false);

  useEffect(() => {
    setSessions(getSessions());
  }, []);

  const handleDelete = (id) => {
    deleteSession(id);
    setSessions(getSessions());
    toast("Session deleted");
  };

  const handleClearAll = () => {
    if (!confirmClear) {
      setConfirmClear(true);
      setTimeout(() => setConfirmClear(false), 4000);
      return;
    }
    clearSessions();
    setSessions([]);
    setConfirmClear(false);
    toast("All sessions cleared");
  };

  const copy = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Copied");
    } catch {
      toast.error("Couldn't copy to the clipboard");
    }
  };

  const speak = (text) => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";
    utterance.rate = getSettings().speechRate;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  return (
    <main className="page">
      <div className="container">
        <header className="page-header">
          <div>
            <span className="eyebrow">History</span>
            <h1>Saved conversations</h1>
            <p>Transcripts you saved from the translator, newest first. They're stored only in this browser.</p>
          </div>
          {sessions.length > 0 && (
            <button className={`btn ${confirmClear ? "btn-primary danger-confirm" : "btn-danger"}`} onClick={handleClearAll}>
              <Trash2 aria-hidden="true" />
              {confirmClear ? "Tap again to clear all" : "Clear all"}
            </button>
          )}
        </header>

        {sessions.length === 0 ? (
          <div className="empty-state">
            <span className="empty-icon"><HistoryIcon aria-hidden="true" /></span>
            <h3>Nothing saved yet</h3>
            <p>Translate a few signs, then press Save to keep the transcript here.</p>
            <Link to="/recognition" className="btn btn-primary">Open the translator</Link>
          </div>
        ) : (
          <ul className="sessions">
            {sessions.map((session) => {
              const text = pretty(session.transcript);
              return (
                <li key={session.id} className="session card">
                  <blockquote>“{text}”</blockquote>
                  <div className="session-foot">
                    <div className="session-meta">
                      <span>{session.date} · {session.time}</span>
                      <span className="session-chip">{session.totalSigns} words</span>
                      <span className="session-chip">{session.avgConfidence}% avg</span>
                    </div>
                    <div className="session-actions">
                      <button className="icon-btn" onClick={() => speak(text)} aria-label="Read aloud" title="Read aloud">
                        <Volume2 aria-hidden="true" />
                      </button>
                      <button className="icon-btn" onClick={() => copy(text)} aria-label="Copy transcript" title="Copy">
                        <Copy aria-hidden="true" />
                      </button>
                      <button className="icon-btn session-delete" onClick={() => handleDelete(session.id)} aria-label="Delete session" title="Delete">
                        <Trash2 aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </main>
  );
};

export default History;
