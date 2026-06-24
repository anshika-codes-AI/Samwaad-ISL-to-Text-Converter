import Card from "../Card/Card";
import ConfidenceMeter from "../ConfidenceMeter/ConfidenceMeter";
import Top3Suggestions from "../Top3Suggestions/Top3Suggestions";
import "./PredictionPanel.css";

const PredictionPanel = ({ prediction, confidence, top3, onSuggestionSelect }) => {
  const displayPrediction = prediction || "Waiting...";

  return (
    <Card className="prediction-panel">
      <p className="panel-kicker">AI Interpreter</p>

      <h2 className="prediction-word">{displayPrediction}</h2>

      <ConfidenceMeter confidence={confidence || 0} />

      <Top3Suggestions
        items={top3 || []}
        onSelect={onSuggestionSelect}
      />
    </Card>
  );
};

export default PredictionPanel;