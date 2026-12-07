import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Hand, Play, Search, Target, X } from "lucide-react";
import { categories, dictionarySigns, VOCABULARY_SIZE } from "../../data/dictionaryData";
import "../../components/Decor/Decor.css";
import "./Dictionary.css";

const TONES = ["pink", "purple", "cyan", "orange"];
const toneFor = (category) => TONES[[...category].reduce((n, c) => n + c.charCodeAt(0), 0) % TONES.length];

const prefersReducedMotion = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const SignCard = ({ sign, onOpen, onPractise }) => {
  const videoRef = useRef(null);

  const play = () => {
    if (videoRef.current && !prefersReducedMotion()) {
      videoRef.current.play().catch(() => {});
    }
  };

  const pause = () => {
    if (videoRef.current) {
      videoRef.current.pause();
      videoRef.current.currentTime = 0.5;
    }
  };

  return (
    <article className="sign-card card" onMouseEnter={play} onMouseLeave={pause}>
      <button
        className="sign-media"
        onClick={() => onOpen(sign)}
        onFocus={play}
        onBlur={pause}
        aria-label={sign.video ? `Watch the sign for ${sign.label}` : `Details for ${sign.label}`}
      >
        {sign.video ? (
          <>
            <video ref={videoRef} src={`${sign.video}#t=0.5`} muted loop playsInline preload="metadata" />
            <span className="sign-play"><Play aria-hidden="true" /></span>
          </>
        ) : (
          <span className={`letter-tile tone-${toneFor(sign.category)}`} aria-hidden="true">
            {sign.label.charAt(0)}
          </span>
        )}
      </button>

      <div className="sign-body">
        <div>
          <h3>{sign.label}</h3>
          <span className="sign-cat">{sign.category}</span>
        </div>
        <button
          className="icon-btn sign-practise"
          onClick={() => onPractise(sign)}
          aria-label={`Practise ${sign.label}`}
          title="Practise this sign"
        >
          <Target aria-hidden="true" />
        </button>
      </div>
    </article>
  );
};

const SignModal = ({ sign, onClose, onPractise }) => {
  const closeRef = useRef(null);

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [onClose]);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal pop-in"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sign-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <div>
            <span className="eyebrow">{sign.category}</span>
            <h2 id="sign-modal-title">{sign.label}</h2>
          </div>
          <button ref={closeRef} className="icon-btn" onClick={onClose} aria-label="Close">
            <X aria-hidden="true" />
          </button>
        </div>

        {sign.video ? (
          <video
            className="modal-video"
            src={sign.video}
            controls
            autoPlay={!prefersReducedMotion()}
            loop
            muted
            playsInline
          />
        ) : (
          <div className="modal-novideo">
            <Hand aria-hidden="true" />
            <p>
              A reference video for <strong>{sign.label}</strong> isn't available yet, but
              Samwaad already recognises this sign.
            </p>
          </div>
        )}

        <button className="btn btn-primary btn-lg modal-cta" onClick={() => onPractise(sign)}>
          <Target aria-hidden="true" /> Practise this sign
        </button>
      </div>
    </div>
  );
};

const Dictionary = () => {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [videoOnly, setVideoOnly] = useState(false);
  const [selected, setSelected] = useState(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return dictionarySigns.filter(
      (sign) =>
        (category === "All" || sign.category === category) &&
        (!videoOnly || sign.video) &&
        (!q || sign.label.toLowerCase().includes(q) || sign.category.toLowerCase().includes(q))
    );
  }, [search, category, videoOnly]);

  const practise = (sign) => navigate("/recognition", { state: { targetSign: sign.word } });

  const reset = () => {
    setSearch("");
    setCategory("All");
    setVideoOnly(false);
  };

  return (
    <main className="page dictionary">
      <div className="container">
        <header className="page-header">
          <div>
            <span className="eyebrow">Dictionary</span>
            <h1>{VOCABULARY_SIZE} signs Samwaad understands</h1>
            <p>Look up any supported word, watch how it's signed, and practise it with live feedback.</p>
          </div>
        </header>

        <div className="dict-toolbar">
          <div className="dict-search">
            <Search aria-hidden="true" />
            <label htmlFor="dict-search" className="sr-only">Search signs</label>
            <input
              id="dict-search"
              className="input"
              type="search"
              placeholder="Search a word or topic…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <label className="dict-toggle">
            <input type="checkbox" className="toggle-input" checked={videoOnly} onChange={(e) => setVideoOnly(e.target.checked)} />
            <span className="switch" aria-hidden="true" />
            With video only
          </label>
        </div>

        <div className="dict-cats" role="group" aria-label="Filter by topic">
          {categories.map((c) => (
            <button key={c} className="chip" aria-pressed={category === c} onClick={() => setCategory(c)}>
              {c}
            </button>
          ))}
        </div>

        <p className="dict-count" aria-live="polite">
          {filtered.length} {filtered.length === 1 ? "sign" : "signs"}
        </p>

        {filtered.length === 0 ? (
          <div className="empty-state">
            <span className="empty-icon"><Search aria-hidden="true" /></span>
            <h3>No signs match</h3>
            <p>Try another word, or clear the filters to see everything.</p>
            <button className="btn btn-secondary" onClick={reset}>Clear filters</button>
          </div>
        ) : (
          <div className="dict-grid">
            {filtered.map((sign) => (
              <SignCard key={sign.word} sign={sign} onOpen={setSelected} onPractise={practise} />
            ))}
          </div>
        )}
      </div>

      {selected && (
        <SignModal sign={selected} onClose={() => setSelected(null)} onPractise={practise} />
      )}
    </main>
  );
};

export default Dictionary;
