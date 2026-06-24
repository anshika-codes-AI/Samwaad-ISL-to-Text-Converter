import { useRef, useState, useEffect } from "react";
import "./Recognition.css";

import SessionStats from "../../components/SessionStats/SessionStats";
import TranscriptPanel from "../../components/TranscriptPanel/TranscriptPanel";
import CameraPanel from "../../components/CameraPanel/CameraPanel";
import PredictionPanel from "../../components/PredictionPanel/PredictionPanel";
import ControlDock from "../../components/ControlDock/ControlDock";

import { saveSession } from "../../services/sessionService";
import { predictVideo } from "../../services/predictionService";
import { exportTranscript } from "../../services/exportService";
import { getSettings } from "../../services/settingsService";
import { useLocation } from "react-router-dom";

const Recognition = () => {
  const location = useLocation();

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const autoModeRef = useRef(null);
  const lastPredictionRef = useRef("");

  const [targetSign, setTargetSign] = useState(
    location.state?.targetSign || null
  );

  const [isCameraOn, setIsCameraOn] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isAutoMode, setIsAutoMode] = useState(false);

  const [prediction, setPrediction] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [top3, setTop3] = useState([]);
  const [transcript, setTranscript] = useState([]);
  const [history, setHistory] = useState([]);

  const [stats, setStats] = useState({
    predictions: 0,
    totalConfidence: 0
  });

  const [settings, setSettings] = useState(getSettings());

  useEffect(() => {
    setSettings(getSettings());
  }, []);

  useEffect(() => {
    if (!isAutoMode) {
      if (autoModeRef.current) {
        clearInterval(autoModeRef.current);
        autoModeRef.current = null;
      }
      return;
    }

    autoModeRef.current = setInterval(() => {
      if (!isRecording && !isProcessing) {
        recordAndPredict();
      }
    }, settings.autoModeInterval * 1000);

    return () => {
      if (autoModeRef.current) {
        clearInterval(autoModeRef.current);
        autoModeRef.current = null;
      }
    };
  }, [isAutoMode, isRecording, isProcessing, settings.autoModeInterval]);

  const addToTranscript = (word, score = confidence) => {
    if (!word || word === "PLEASE_REPEAT" || word === "ERROR") return;

    if (lastPredictionRef.current === word) return;

    lastPredictionRef.current = word;

    setTranscript((prev) => [...prev, word]);

    setHistory((prev) => [
      {
        word,
        confidence: score,
        time: new Date().toLocaleTimeString()
      },
      ...prev
    ]);
  };

  const toggleCamera = async () => {
    try {
      if (isCameraOn) {
        streamRef.current?.getTracks().forEach((track) => {
          track.stop();
        });

        streamRef.current = null;

        if (videoRef.current) {
          videoRef.current.srcObject = null;
        }

        setIsCameraOn(false);
        setIsAutoMode(false);
        setIsRecording(false);
        return;
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          frameRate: { ideal: 30 },
          facingMode: "user"
        },
        audio: false
      });

      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      const videoTrack = stream.getVideoTracks()[0];
      console.log("Camera settings:", videoTrack.getSettings());

      setIsCameraOn(true);
    } catch (error) {
      console.error("Camera error:", error);
      alert("Camera permission denied or unavailable.");
    }
  };

  const getRecorderOptions = () => {
    if (MediaRecorder.isTypeSupported("video/webm;codecs=vp9")) {
      return {
        mimeType: "video/webm;codecs=vp9",
        videoBitsPerSecond: 5000000
      };
    }

    if (MediaRecorder.isTypeSupported("video/webm;codecs=vp8")) {
      return {
        mimeType: "video/webm;codecs=vp8",
        videoBitsPerSecond: 5000000
      };
    }

    return {
      mimeType: "video/webm",
      videoBitsPerSecond: 5000000
    };
  };

  const recordAndPredict = async () => {
    if (!streamRef.current || isRecording || isProcessing) return;

    chunksRef.current = [];

    const recorderOptions = getRecorderOptions();
    const recorder = new MediaRecorder(streamRef.current, recorderOptions);

    recorderRef.current = recorder;

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        chunksRef.current.push(event.data);
      }
    };

    recorder.onstop = async () => {
      const videoBlob = new Blob(chunksRef.current, {
        type: recorderOptions.mimeType
      });

      console.log("Recorded video size:", videoBlob.size, "bytes");

      try {
        setIsProcessing(true);

        const result = await predictVideo(videoBlob);

        if (result.status === "success") {
          setPrediction(result.prediction);
          setConfidence(result.confidence);
          setTop3(result.top3 || []);

          setStats((prev) => ({
            predictions: prev.predictions + 1,
            totalConfidence: prev.totalConfidence + result.confidence
          }));

          if (
            result.prediction !== "PLEASE_REPEAT" &&
            result.confidence >= settings.confidenceThreshold
          ) {
            addToTranscript(result.prediction, result.confidence);
          }
        } else {
          console.error("Backend error:", result);
          setPrediction("ERROR");
        }
      } catch (error) {
        console.error("Prediction error:", error);
        setPrediction("ERROR");
      } finally {
        setIsProcessing(false);
      }
    };

    recorder.start();
    setIsRecording(true);

    setTimeout(() => {
      recorder.stop();
      setIsRecording(false);
    }, settings.recordingDuration * 1000);
  };

  const handleSuggestionSelect = (label) => {
    setPrediction(label);
    setConfidence(1);
    addToTranscript(label, 1);
  };

  const clearAll = () => {
    setPrediction("");
    setConfidence(0);
    setTop3([]);
    setTranscript([]);
    setHistory([]);
    lastPredictionRef.current = "";

    setStats({
      predictions: 0,
      totalConfidence: 0
    });
  };

  const copyTranscript = async () => {
    await navigator.clipboard.writeText(transcript.join(" "));
  };

  const speakTranscript = () => {
    const text = transcript.join(" ");
    if (!text) return;

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";
    utterance.rate = settings.speechRate;
    window.speechSynthesis.speak(utterance);
  };

  const toggleAutoMode = () => {
    if (!isCameraOn) {
      alert("Start camera first.");
      return;
    }

    setIsAutoMode((prev) => !prev);
  };

  const avgConfidence =
    stats.predictions > 0
      ? ((stats.totalConfidence / stats.predictions) * 100).toFixed(1)
      : 0;

  const saveCurrentSession = () => {
    if (transcript.length === 0) {
      alert("No transcript to save.");
      return;
    }

    saveSession({
      date: new Date().toLocaleDateString(),
      time: new Date().toLocaleTimeString(),
      transcript: transcript.join(" "),
      totalSigns: transcript.length,
      avgConfidence
    });

    alert("Session saved successfully.");
  };

  const handleExport = () => {
    exportTranscript({
      transcript,
      totalSigns: stats.predictions,
      avgConfidence
    });
  };

  return (
    <div className="recognition-page">
      {targetSign && (
        <div className="practice-banner">
          <div className="practice-banner-text">
            <span>Practice Target</span>
            <strong>{targetSign}</strong>
          </div>

          <button
            className="close-practice-btn"
            onClick={() => setTargetSign(null)}
          >
            ×
          </button>
        </div>
      )}

      <div className="recognition-grid">
        <TranscriptPanel
          transcript={transcript}
          history={history}
          onCopy={copyTranscript}
          onSpeak={speakTranscript}
          onExport={handleExport}
          onSave={saveCurrentSession}
          onClear={clearAll}
        />

        <CameraPanel
          videoRef={videoRef}
          isCameraOn={isCameraOn}
          isRecording={isRecording}
          isProcessing={isProcessing}
        />

        <div className="right-panel-stack">
          <PredictionPanel
            prediction={prediction || "Waiting..."}
            confidence={confidence}
            top3={top3}
            onSuggestionSelect={handleSuggestionSelect}
          />

          <SessionStats
            totalSigns={stats.predictions}
            avgConfidence={avgConfidence}
            autoMode={isAutoMode}
          />
        </div>
      </div>

      <ControlDock
        isCameraOn={isCameraOn}
        isRecording={isRecording}
        isAutoMode={isAutoMode}
        onStartCamera={toggleCamera}
        onRecord={recordAndPredict}
        onAutoMode={toggleAutoMode}
        onClear={clearAll}
      />
    </div>
  );
};

export default Recognition;