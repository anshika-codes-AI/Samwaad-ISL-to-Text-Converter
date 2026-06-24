import { useEffect, useState } from "react";
import { getSessions, deleteSession, clearSessions } from "../../services/sessionService";
import "./History.css";

const History = () => {
  const [sessions, setSessions] = useState([]);

  useEffect(() => {
    setSessions(getSessions());
  }, []);

  const handleDelete = (id) => {
    deleteSession(id);
    setSessions(getSessions());
  };

  const handleClearAll = () => {
    clearSessions();
    setSessions([]);
  };

  return (
    <div className="history-page">
      <div className="history-header">
        <p className="panel-kicker">Saved Sessions</p>
        <h1>Translation History</h1>
        <button onClick={handleClearAll}>Clear All</button>
      </div>

      <div className="history-cards">
        {sessions.length === 0 ? (
          <p className="empty-history">No saved sessions yet.</p>
        ) : (
          sessions.map((session) => (
            <div className="history-card" key={session.id}>
              <div>
                <h3>{session.transcript}</h3>
                <p>{session.date} · {session.time}</p>
              </div>

              <div className="history-meta">
                <span>{session.totalSigns} Signs</span>
                <span>{session.avgConfidence}% Avg</span>
              </div>

              <button onClick={() => handleDelete(session.id)}>
                Delete
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default History;