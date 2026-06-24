import "./ConfidenceMeter.css";

const ConfidenceMeter = ({ confidence = 0 }) => {
  const percent = Math.round(confidence * 100);

  return (
    <div className="confidence-meter">
      <div className="confidence-ring">
        <span>{percent}%</span>
      </div>
      <p>Confidence</p>
    </div>
  );
};

export default ConfidenceMeter;