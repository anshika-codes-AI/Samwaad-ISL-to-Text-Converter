import "./SessionStats.css";

const SessionStats = ({ totalSigns, avgConfidence, autoMode }) => {
  return (
    <div className="session-stats">
      <p className="stats-title">Session Stats</p>

      <div className="stats-grid">
        <div className="stat-item">
          <span>{totalSigns}</span>
          <small>Signs</small>
        </div>

        <div className="stat-item">
          <span>{avgConfidence}%</span>
          <small>Avg Confidence</small>
        </div>

        <div className="stat-item">
          <span>{autoMode ? "ON" : "OFF"}</span>
          <small>Auto Mode</small>
        </div>
      </div>
    </div>
  );
};

export default SessionStats;