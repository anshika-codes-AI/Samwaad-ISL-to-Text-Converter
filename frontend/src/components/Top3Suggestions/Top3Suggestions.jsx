import "./Top3Suggestions.css";

const Top3Suggestions = ({ items = [], onSelect }) => {
  return (
    <div className="top3-box">
      <p className="top3-title">Top Suggestions</p>

      <div className="top3-list">
        {items.map((item, index) => (
          <button
            key={index}
            className="top3-chip"
            onClick={() => onSelect?.(item.label)}
          >
            <span>{item.label}</span>
            <small>{Math.round(item.confidence * 100)}%</small>
          </button>
        ))}
      </div>
    </div>
  );
};

export default Top3Suggestions;