import Card from "../Card/Card";
import StatusBadge from "../StatusBadge/StatusBadge";
import "./CameraPanel.css";

const CameraPanel = ({ videoRef, isCameraOn, isRecording, isProcessing }) => {
  return (
    <Card className="camera-panel">
      <div className="camera-topbar">
        <p className="panel-kicker">Live Camera</p>

        <div className="camera-status-list">
          <StatusBadge
            label={isCameraOn ? "Camera Active" : "Camera Off"}
            type={isCameraOn ? "active" : "neutral"}
          />

          <StatusBadge
            label={isRecording ? "Recording" : "Ready"}
            type={isRecording ? "warning" : "neutral"}
          />
        </div>
      </div>

      <div className={`camera-frame ${isRecording ? "recording" : ""}`}>
        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          className="camera-video"
        />

        {!isCameraOn && (
          <div className="camera-placeholder">
            <h3>Camera Preview</h3>
            <p>Start camera to begin sign recognition.</p>
          </div>
        )}

        {isProcessing && (
          <div className="processing-overlay">
            Processing Sign...
          </div>
        )}
      </div>
    </Card>
  );
};

export default CameraPanel;