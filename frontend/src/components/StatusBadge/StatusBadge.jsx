import "./StatusBadge.css";

const StatusBadge = ({ label, type = "neutral" }) => {
  return (
    <span className={`status-badge ${type}`}>
      <span className="status-dot" />
      {label}
    </span>
  );
};

export default StatusBadge;