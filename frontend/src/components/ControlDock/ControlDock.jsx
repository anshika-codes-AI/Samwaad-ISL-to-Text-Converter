import "./ControlDock.css";

const ControlDock = ({
  isCameraOn,
  isRecording,
  isAutoMode,
  onStartCamera,
  onRecord,
  onAutoMode,
  onClear
}) => {
  return (
    <div className="control-dock">
      <button
        className={`dock-btn primary ${isCameraOn ? "stop-camera" : ""}`}
        onClick={onStartCamera}
      >
        {isCameraOn ? "Stop Camera" : "Start Camera"}
      </button>

      <button
        className={`dock-btn ${isRecording ? "recording" : ""}`}
        onClick={onRecord}
        disabled={!isCameraOn}
      >
        {isRecording ? "Recording..." : "Predict Sign"}
      </button>

      <button
        className={`dock-btn ${isAutoMode ? "active" : ""}`}
        onClick={onAutoMode}
        disabled={!isCameraOn}
      >
        Auto Mode
      </button>

      <button
        className="dock-btn ghost"
        onClick={onClear}
      >
        Clear
      </button>
    </div>
  );
};

export default ControlDock;