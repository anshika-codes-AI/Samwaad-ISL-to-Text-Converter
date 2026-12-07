import { Bookmark, Copy, Delete, Download, Loader2, Sparkles, Trash2, Volume2 } from "lucide-react";
import { displayWord } from "../../data/dictionaryData";
import { SENTENCE_LANGUAGES } from "../../services/predictionService";

const SOURCE_LABEL = { gemini: "Gemini", claude: "Claude", rules: "Offline" };
import "./TranscriptPanel.css";

const TranscriptPanel = ({
  transcript = [],
  history = [],
  stats,
  onUndo,
  onClear,
  onCopy,
  onSpeak,
  onExport,
  onSave,
  sentence,
  isBuilding,
  onMakeSentence,
  onSpeakText,
  sentenceLang = "hi",
  onSentenceLangChange
}) => {
  const empty = transcript.length === 0;
  const lang = SENTENCE_LANGUAGES.find((l) => l.code === sentence?.language);

  return (
    <section className="transcript card" aria-labelledby="transcript-title">
      <div className="transcript-head">
        <div>
          <span className="eyebrow">Transcript</span>
          <h2 id="transcript-title" className="sr-only">Transcript</h2>
        </div>
        <div className="transcript-tools">
          <button className="icon-btn" onClick={onExport} disabled={empty} aria-label="Export as text file" title="Export as text file">
            <Download aria-hidden="true" />
          </button>
          <button className="icon-btn" onClick={onUndo} disabled={empty} aria-label="Remove last word" title="Remove last word">
            <Delete aria-hidden="true" />
          </button>
          <button className="icon-btn" onClick={onClear} disabled={empty && history.length === 0} aria-label="Clear transcript" title="Clear">
            <Trash2 aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className={`sentence ${empty ? "is-empty" : ""}`} aria-live="polite">
        {empty ? (
          "Recognised words build your sentence here."
        ) : (
          transcript.map((word, i) => (
            <span key={`${word}-${i}`} className={`token ${i === transcript.length - 1 ? "is-last" : ""}`}>
              {displayWord(word)}
            </span>
          ))
        )}
      </div>

      {sentence && (
        <div className="built-sentence" aria-live="polite">
          <div className="built-head">
            <span className="eyebrow">Sentence</span>
            <span className={`built-source ${sentence.source}`}
              title={sentence.note || `Written by ${SOURCE_LABEL[sentence.source]}`}>
              {SOURCE_LABEL[sentence.source] || sentence.source}
            </span>
          </div>
          <div className="built-line">
            <p lang="en">{sentence.english}</p>
            <button className="icon-btn" onClick={() => onSpeakText(sentence.english, "en-IN")} aria-label="Speak English sentence" title="Speak">
              <Volume2 aria-hidden="true" />
            </button>
          </div>
          {sentence.translation && (
            <div className="built-line">
              <p lang={sentence.language} dir={sentence.language === "ur" ? "rtl" : undefined}>{sentence.translation}</p>
              <button className="icon-btn" onClick={() => onSpeakText(sentence.translation, lang?.speech || "hi-IN")}
                aria-label="Speak translated sentence" title="Speak">
                <Volume2 aria-hidden="true" />
              </button>
            </div>
          )}
          {sentence.note && !sentence.translation && sentence.language !== "en" && (
            <p className="built-alts">{sentence.note}</p>
          )}
          {sentence.alternatives?.length > 0 && (
            <p className="built-alts">Or: {sentence.alternatives.join(" · ")}</p>
          )}
        </div>
      )}

      <div className="transcript-actions">
        <select
          className="lang-select"
          value={sentenceLang}
          onChange={(e) => onSentenceLangChange(e.target.value)}
          aria-label="Sentence language"
          title="Language for the sentence (English is always included)"
        >
          {SENTENCE_LANGUAGES.map((l) => (
            <option key={l.code} value={l.code}>{l.name}</option>
          ))}
        </select>
        <button className="btn btn-primary btn-sm" onClick={onMakeSentence} disabled={empty || isBuilding}>
          {isBuilding ? <Loader2 className="spin" aria-hidden="true" /> : <Sparkles aria-hidden="true" />}
          {isBuilding ? "Building…" : "Make sentence"}
        </button>
        <button className="btn btn-secondary btn-sm" onClick={onSpeak} disabled={empty}>
          <Volume2 aria-hidden="true" /> Speak
        </button>
        <button className="btn btn-secondary btn-sm" onClick={onCopy} disabled={empty}>
          <Copy aria-hidden="true" /> Copy
        </button>
        <button className="btn btn-secondary btn-sm" onClick={onSave} disabled={empty}>
          <Bookmark aria-hidden="true" /> Save
        </button>
      </div>

      <dl className="stats">
        <div><dt>Signs read</dt><dd>{stats.predictions}</dd></div>
        <div><dt>Avg confidence</dt><dd>{stats.predictions ? `${stats.avgConfidence}%` : "—"}</dd></div>
        <div><dt>Words kept</dt><dd>{transcript.length}</dd></div>
      </dl>

      {history.length > 0 && (
        <div className="recent">
          <span className="recent-title">Recent</span>
          <ul>
            {history.slice(0, 5).map((item, i) => (
              <li key={i}>
                <span>{displayWord(item.word)}</span>
                <small>{Math.round(item.confidence * 100)}% · {item.time}</small>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
};

export default TranscriptPanel;
