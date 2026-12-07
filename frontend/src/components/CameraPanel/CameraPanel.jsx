import { useEffect, useState } from "react";
import { Camera, CameraOff, Loader2, Repeat, Scan, Video } from "lucide-react";
import "./CameraPanel.css";

const Countdown = ({ seconds }) => {
  const [left, setLeft] = useState(seconds);

  useEffect(() => {
    setLeft(seconds);
    const started = Date.now();
    const id = setInterval(() => {
      setLeft(Math.max(0, Math.ceil(seconds - (Date.now() - started) / 1000)));
    }, 100);
    return () => clearInterval(id);
  }, [seconds]);

  return <span className="countdown">{left}s</span>;
};

const CameraPanel = ({
  videoRef,
  isCameraOn,
  isRecording,
  isProcessing,
  isAutoMode,
  recordingDuration,
  onToggleCamera,
  onCapture,
  onToggleAuto
}) => {
  const state = isRecording ? "recording" : isProcessing ? "processing" : isCameraOn ? "ready" : "off";

  return (
    <section className="camera card" aria-label="Camera">
      <div className={`stage stage-${state}`}>
        <video ref={videoRef} autoPlay muted playsInline className="stage-video" />

        {state === "off" && (
          <div className="stage-empty">
            <span className="stage-empty-icon"><Camera aria-hidden="true" /></span>
            <h2>Your camera is off</h2>
            <p>Sit about an arm's length away with your upper body and both hands in view.</p>
            <button className="btn btn-primary btn-lg" onClick={onToggleCamera}>
              <Camera aria-hidden="true" /> Turn on camera
            </button>
          </div>
        )}

        {isCameraOn && (
          <>
            <div className="frame-guides" aria-hidden="true">
              <i /><i /><i /><i />
            </div>

            <div className="stage-top">
              {isRecording ? (
                <span className="stage-pill pill-rec">
                  <span className="rec-dot" /> Recording <Countdown seconds={recordingDuration} />
                </span>
              ) : isProcessing ? (
                <span className="stage-pill">
                  <Loader2 className="spin" aria-hidden="true" /> Reading your sign
                </span>
              ) : (
                <span className="stage-pill">
                  <span className="live-dot" /> Camera on
                </span>
              )}

              {isAutoMode && (
                <span className="stage-pill pill-auto">
                  <Repeat aria-hidden="true" /> Auto
                </span>
              )}
            </div>

            {isRecording && (
              <div className="rec-progress" aria-hidden="true">
                <i style={{ animationDuration: `${recordingDuration}s` }} />
              </div>
            )}

            {isProcessing && (
              <div className="stage-processing">
                <Scan aria-hidden="true" />
              </div>
            )}

            {state === "ready" && (
              <p className="stage-hint">Keep your hands inside the frame, then capture one sign.</p>
            )}
          </>
        )}
      </div>

      <div className="camera-controls">
        <button
          className={`btn ${isCameraOn ? "btn-ghost" : "btn-secondary"} control-side`}
          onClick={onToggleCamera}
        >
          {isCameraOn ? <CameraOff aria-hidden="true" /> : <Camera aria-hidden="true" />}
          <span>{isCameraOn ? "Camera off" : "Camera on"}</span>
        </button>

        <div className="capture-wrap">
          <button
            className={`capture ${isRecording ? "is-recording" : ""}`}
            onClick={onCapture}
            disabled={!isCameraOn || isRecording || isProcessing}
            aria-label={isRecording ? "Recording sign" : "Capture sign"}
          >
            {isProcessing ? <Loader2 className="spin" aria-hidden="true" /> : <Video aria-hidden="true" />}
          </button>
          <span className="capture-label">
            {isRecording ? "Signing…" : isProcessing ? "Translating…" : <>Capture <kbd>Space</kbd></>}
          </span>
        </div>

        <label className={`auto-toggle control-side ${!isCameraOn ? "is-disabled" : ""}`}>
          <input
            type="checkbox"
            className="toggle-input"
            checked={isAutoMode}
            onChange={onToggleAuto}
            disabled={!isCameraOn}
          />
          <span className="switch" aria-hidden="true" />
          <span>Auto mode</span>
        </label>
      </div>
    </section>
  );
};

export default CameraPanel;
