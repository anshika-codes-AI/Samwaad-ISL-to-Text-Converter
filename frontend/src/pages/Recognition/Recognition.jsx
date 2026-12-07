import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { CheckCircle2, Target, X } from "lucide-react";
import "./Recognition.css";

import CameraPanel from "../../components/CameraPanel/CameraPanel";
import PredictionPanel from "../../components/PredictionPanel/PredictionPanel";
import TranscriptPanel from "../../components/TranscriptPanel/TranscriptPanel";
import WhyPanel from "../../components/WhyPanel/WhyPanel";

import { saveSession } from "../../services/SessionService";
import { checkHealth, makeSentence, predictVideo } from "../../services/predictionService";
import { exportTranscript } from "../../services/exportService";
import { getSettings } from "../../services/settingsService";
import { toast } from "../../services/toastService";
import { displayWord } from "../../data/dictionaryData";

const getRecorderOptions = () => {
  for (const mimeType of ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"]) {
    if (MediaRecorder.isTypeSupported(mimeType)) {
      return { mimeType, videoBitsPerSecond: 5000000 };
    }
  }
  return {};
};

const BackendStatus = ({ status }) => {
  const label = {
    checking: "Connecting to translator…",
    ready: "Translator ready",
    offline: "Translator offline"
  }[status];

  return (
    <span className={`backend-status is-${status}`} role="status">
      <span className="backend-dot" aria-hidden="true" />
      {label}
    </span>
  );
};

const Recognition = () => {
  const location = useLocation();

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const autoModeRef = useRef(null);
  const sessionRef = useRef(null);

  const [settings] = useState(getSettings);
  const [backend, setBackend] = useState("checking");
  const [targetSign, setTargetSign] = useState(location.state?.targetSign || null);

  const [isCameraOn, setIsCameraOn] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isAutoMode, setIsAutoMode] = useState(false);

  const [result, setResult] = useState(null);
  const [transcript, setTranscript] = useState([]);
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState({ predictions: 0, totalConfidence: 0 });

  const avgConfidence =
    stats.predictions > 0 ? ((stats.totalConfidence / stats.predictions) * 100).toFixed(1) : 0;

  // ---------- Backend health ----------

  useEffect(() => {
    let cancelled = false;
    checkHealth().then((info) => {
      if (!cancelled) setBackend(info ? "ready" : "offline");
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // ---------- Camera cleanup + auto-save on leave ----------

  sessionRef.current = { transcript, avgConfidence };

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      const { transcript: words, avgConfidence: avg } = sessionRef.current;
      if (settings.autoSaveSessions && words.length > 0) {
        saveSession({
          date: new Date().toLocaleDateString(),
          time: new Date().toLocaleTimeString(),
          transcript: words.join(" "),
          totalSigns: words.length,
          avgConfidence: avg
        });
      }
    };
  }, [settings.autoSaveSessions]);

  // ---------- Transcript ----------

  const addToTranscript = useCallback((word, score, { allowRepeat = false } = {}) => {
    if (!word || word === "PLEASE_REPEAT") return;

    setTranscript((prev) => {
      if (!allowRepeat && prev[prev.length - 1] === word) return prev;
      return [...prev, word];
    });

    setHistory((prev) => [
      { word, confidence: score, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) },
      ...prev
    ]);
  }, []);

  // ---------- Camera ----------

  const toggleCamera = async () => {
    if (isCameraOn) {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
      setIsCameraOn(false);
      setIsAutoMode(false);
      setIsRecording(false);
      return;
    }

    try {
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
      if (videoRef.current) videoRef.current.srcObject = stream;
      setIsCameraOn(true);
    } catch (error) {
      console.error("Camera error:", error);
      toast.error("Couldn't start the camera. Check the browser's camera permission.");
    }
  };

  // ---------- Record + predict ----------

  const recordAndPredict = useCallback(() => {
    if (!streamRef.current || isRecording || isProcessing) return;

    chunksRef.current = [];
    const recorderOptions = getRecorderOptions();
    const recorder = new MediaRecorder(streamRef.current, recorderOptions);
    recorderRef.current = recorder;

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunksRef.current.push(event.data);
    };

    recorder.onstop = async () => {
      const videoBlob = new Blob(chunksRef.current, { type: recorderOptions.mimeType || "video/webm" });
      setIsProcessing(true);

      try {
        const response = await predictVideo(videoBlob);

        if (response.status !== "success") {
          console.error("Backend error:", response);
          setResult({ id: Date.now(), status: "error" });
          return;
        }

        setBackend("ready");
        setResult({ id: Date.now(), ...response });
        setStats((prev) => ({
          predictions: prev.predictions + 1,
          totalConfidence: prev.totalConfidence + response.confidence
        }));

        if (response.prediction !== "PLEASE_REPEAT" && response.confidence >= settings.confidenceThreshold) {
          addToTranscript(response.prediction, response.confidence);
        }
      } catch (error) {
        console.error("Prediction error:", error);
        setBackend("offline");
        setResult({ id: Date.now(), status: "error" });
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
  }, [isRecording, isProcessing, settings, addToTranscript]);

  // Auto mode: capture again a few seconds after each result.
  useEffect(() => {
    if (!isAutoMode || isRecording || isProcessing) return;
    autoModeRef.current = setTimeout(recordAndPredict, settings.autoModeInterval * 1000);
    return () => clearTimeout(autoModeRef.current);
  }, [isAutoMode, isRecording, isProcessing, settings.autoModeInterval, recordAndPredict]);

  // Space bar captures a sign.
  useEffect(() => {
    const onKey = (e) => {
      if (e.code !== "Space" || e.repeat) return;
      const tag = document.activeElement?.tagName;
      if (["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(tag)) return;
      if (!isCameraOn) return;
      e.preventDefault();
      recordAndPredict();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isCameraOn, recordAndPredict]);

  // ---------- Actions ----------

  const handleSuggestionSelect = (label) => {
    addToTranscript(label, 1, { allowRepeat: true });
    toast.success(`Added “${displayWord(label)}”`);
  };

  const undoLast = () => setTranscript((prev) => prev.slice(0, -1));

  const clearAll = () => {
    setResult(null);
    setTranscript([]);
    setHistory([]);
    setStats({ predictions: 0, totalConfidence: 0 });
  };

  const copyTranscript = async () => {
    try {
      await navigator.clipboard.writeText(transcript.join(" "));
      toast.success("Transcript copied");
    } catch {
      toast.error("Couldn't copy to the clipboard");
    }
  };

  const speakTranscript = () => {
    const text = transcript.map(displayWord).join(" ");
    if (!text) return;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";
    utterance.rate = settings.speechRate;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  // ---------- Sentence builder (NLP) ----------

  const [sentence, setSentence] = useState(null);
  const [isBuilding, setIsBuilding] = useState(false);
  const [sentenceLang, setSentenceLang] = useState(
    () => localStorage.getItem("samwaad_sentence_lang") || "hi"
  );

  const changeSentenceLang = (code) => {
    setSentenceLang(code);
    localStorage.setItem("samwaad_sentence_lang", code);
  };

  // A built sentence belongs to the words and language it was made from; drop it when they change.
  useEffect(() => setSentence(null), [transcript, sentenceLang]);

  // Ignore a reply that arrives after the words changed.
  const sentenceWordsRef = useRef(transcript);
  sentenceWordsRef.current = transcript;

  const buildSentence = async () => {
    if (transcript.length === 0) return;
    setIsBuilding(true);
    try {
      const words = transcript;
      const result = await makeSentence(words, sentenceLang);
      if (sentenceWordsRef.current === words) setSentence(result);
    } catch {
      toast.error("Couldn't build a sentence. Is the backend running?");
    } finally {
      setIsBuilding(false);
    }
  };

  const speakText = (text, lang) => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = settings.speechRate;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  const toggleAutoMode = () => {
    if (!isCameraOn) return;
    setIsAutoMode((prev) => !prev);
  };

  const saveCurrentSession = () => {
    saveSession({
      date: new Date().toLocaleDateString(),
      time: new Date().toLocaleTimeString(),
      transcript: transcript.join(" "),
      totalSigns: transcript.length,
      avgConfidence
    });
    toast.success("Session saved to History");
  };

  const handleExport = () => {
    exportTranscript({ transcript, totalSigns: stats.predictions, avgConfidence });
  };

  const practiceMatched =
    targetSign && result?.status === "success" && result.prediction === targetSign;
  const practiceMissed =
    targetSign && result?.status === "success" && result.prediction !== targetSign;

  return (
    <main className="recognition">
      <div className="container">
        <header className="rec-header">
          <div>
            <h1>Translate</h1>
            <p className="muted">Sign one word at a time. Words you're confident about join the transcript.</p>
          </div>
          <BackendStatus status={backend} />
        </header>

        {targetSign && (
          <div className={`practice ${practiceMatched ? "is-match" : ""}`}>
            <span className="practice-icon">
              {practiceMatched ? <CheckCircle2 aria-hidden="true" /> : <Target aria-hidden="true" />}
            </span>
            <div className="practice-text">
              <span>Practising</span>
              <strong>{displayWord(targetSign)}</strong>
            </div>
            <p className="practice-feedback" aria-live="polite">
              {practiceMatched
                ? "Nailed it! That's the sign."
                : practiceMissed
                  ? `That looked like “${displayWord(result.prediction)}”. Try again.`
                  : "Capture the sign when you're ready."}
            </p>
            <Link to="/dictionary" className="btn btn-ghost btn-sm practice-change">Change</Link>
            <button className="icon-btn" onClick={() => setTargetSign(null)} aria-label="Stop practising">
              <X aria-hidden="true" />
            </button>
          </div>
        )}

        <div className="rec-grid">
          <CameraPanel
            videoRef={videoRef}
            isCameraOn={isCameraOn}
            isRecording={isRecording}
            isProcessing={isProcessing}
            isAutoMode={isAutoMode}
            recordingDuration={settings.recordingDuration}
            onToggleCamera={toggleCamera}
            onCapture={recordAndPredict}
            onToggleAuto={toggleAutoMode}
          />

          <div className="rec-side">
            <PredictionPanel
              result={result}
              threshold={settings.confidenceThreshold}
              onSuggestionSelect={handleSuggestionSelect}
            />
            {result?.status === "success" && result.explanation && (
              <WhyPanel explanation={result.explanation} />
            )}
            <TranscriptPanel
              transcript={transcript}
              history={history}
              stats={{ predictions: stats.predictions, avgConfidence }}
              onUndo={undoLast}
              onClear={clearAll}
              onCopy={copyTranscript}
              onSpeak={speakTranscript}
              onExport={handleExport}
              onSave={saveCurrentSession}
              sentence={sentence}
              isBuilding={isBuilding}
              onMakeSentence={buildSentence}
              sentenceLang={sentenceLang}
              onSentenceLangChange={changeSentenceLang}
              onSpeakText={speakText}
            />
          </div>
        </div>
      </div>
    </main>
  );
};

export default Recognition;
