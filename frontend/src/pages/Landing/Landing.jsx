import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Captions,
  ChevronLeft,
  ChevronRight,
  Hand,
  ScanLine,
  Volume2
} from "lucide-react";
import { Sparkle, IconTile } from "../../components/Decor/Decor";
import Tilt from "../../components/Decor/Tilt";
import { VOCABULARY_SIZE } from "../../data/dictionaryData";
import "./Landing.css";

const TILES = [
  { icon: Hand, tone: "pink", label: "Sign", text: "Sign one word to any webcam." },
  { icon: ScanLine, tone: "purple", label: "Capture", text: "75 landmarks tracked every frame." },
  { icon: Captions, tone: "cyan", label: "Translate", text: "The model turns motion into a word." },
  { icon: Volume2, tone: "orange", label: "Speak", text: "Read it, copy it, or say it aloud." }
];

/* ---------- Card illustrations (pure CSS + icons, no photos) ---------- */

const SignArt = () => (
  <div className="art art-sign" aria-hidden="true">
    <div className="art-window">
      <div className="art-window-bar"><i /><i /><i /></div>
      <div className="art-window-body">
        <IconTile icon={Hand} tone="pink" size="sm" />
        <span className="art-rec"><b /> REC</span>
      </div>
    </div>
    <Sparkle size={16} color="var(--accent)" className="art-spark" />
  </div>
);

// A hand drawn as landmark points, like the model sees it.
const HAND_POINTS = [
  [50, 92], [36, 80], [28, 66], [22, 54], [18, 44],
  [40, 56], [38, 38], [37, 26], [36, 16],
  [50, 54], [50, 34], [50, 22], [50, 10],
  [60, 56], [62, 38], [63, 27], [64, 18],
  [70, 60], [74, 46], [76, 37], [78, 30]
];
const HAND_LINES = [
  [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11],
  [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]
];

const ReadArt = () => (
  <div className="art art-read" aria-hidden="true">
    <svg viewBox="0 0 100 100" className="art-hand">
      {HAND_LINES.map(([a, b], i) => (
        <line key={i} x1={HAND_POINTS[a][0]} y1={HAND_POINTS[a][1]} x2={HAND_POINTS[b][0]} y2={HAND_POINTS[b][1]} />
      ))}
      {HAND_POINTS.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={i === 0 ? 3.6 : [4, 8, 12, 16, 20].includes(i) ? 3 : 2.4} />
      ))}
    </svg>
    <span className="art-chip">21 points</span>
  </div>
);

const SpeakArt = () => (
  <div className="art art-speak" aria-hidden="true">
    <span className="bubble bubble-a">Hello!</span>
    <span className="bubble bubble-b">My name is Asha</span>
    <IconTile icon={Volume2} tone="orange" size="sm" className="art-speaker" />
  </div>
);

const CARDS = [
  { title: ["Sign To", "Your Camera"], text: "Record one word at a time from an arm's length away.", art: SignArt },
  { title: ["We Read", "The Motion"], text: "MediaPipe landmarks and a BiLSTM model read each sign.", art: ReadArt, featured: true },
  { title: ["Words You", "Can Share"], text: "Your transcript is ready to copy, save, or speak aloud.", art: SpeakArt }
];

// Each wordmark letter's 3D depth takes one of the four brand colours.
const LETTER_HUES = ["#f59fc3", "#9d8cff", "#6fcce2", "#ffb054"];

// Floating 3D clay shapes behind the hero (Three.js, loaded only on this page).
const FloatStage = () => {
  const ref = useRef(null);

  useEffect(() => {
    let scene = null;
    let cancelled = false;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    import("../../three/floatScene")
      .then(({ initFloatScene }) => {
        if (!cancelled && ref.current) scene = initFloatScene(ref.current, { reducedMotion });
      })
      .catch((err) => console.warn("3D shapes unavailable:", err));
    return () => {
      cancelled = true;
      scene?.dispose();
    };
  }, []);

  return <div ref={ref} className="float-stage" aria-hidden="true" />;
};

const Landing = () => {
  const [active, setActive] = useState(0);
  const [cardIndex, setCardIndex] = useState(0);
  const cardsRef = useRef(null);

  const stepTile = (d) => setActive((i) => (i + d + TILES.length) % TILES.length);

  const scrollCards = (d) => {
    const el = cardsRef.current;
    if (!el) return;
    const card = el.querySelector(".hw-card");
    el.scrollBy({ left: d * ((card?.offsetWidth || 300) + 16), behavior: "smooth" });
  };

  const onCardsScroll = () => {
    const el = cardsRef.current;
    const card = el?.querySelector(".hw-card");
    if (!el || !card) return;
    setCardIndex(Math.round(el.scrollLeft / (card.offsetWidth + 16)));
  };

  return (
    <main className="home">
      {/* ---------- Hero ---------- */}
      <section className="hero container">
        <FloatStage />
        <div className="hero-badges rise-in">
          <span>Sign-to-Text</span>
          <span>2026 ©</span>
        </div>

        <Sparkle size={26} className="spark spark-1" />
        <Sparkle size={18} className="spark spark-2" color="var(--lilac)" />
        <Sparkle size={30} className="spark spark-3" />
        <Sparkle size={16} className="spark spark-4" color="var(--accent)" />

        <span className="hero-kicker rise-in">
          <Sparkle size={14} color="var(--accent)" twinkle={false} />
          Indian Sign Language → Text &amp; Speech
        </span>

        <h1 className="wordmark" aria-label="Samwaad">
          <span className="wordmark-glow" aria-hidden="true" />
          <span className="wordmark-text" aria-hidden="true">
            {"Samwaad".split("").map((ch, i) => (
              <span key={i} className="wm-letter" style={{ "--i": i, "--hue": LETTER_HUES[i % LETTER_HUES.length] }}>
                {ch}
              </span>
            ))}
          </span>
          <span className="wordmark-pill" aria-hidden="true">
            <Sparkle size={30} color="#fff" twinkle={false} className="spin-3d" />
          </span>
          <span className="wordmark-sticker" lang="hi">
            संवाद <em>· dialogue</em>
          </span>
        </h1>

        <p className="hero-tagline">
          Turn every sign into <span className="marker">clear spoken words.</span>
        </p>

        <div className="hero-meta rise-in rise-in-2">
          <p className="hero-stats">
            Understands more than
            <strong>{VOCABULARY_SIZE} WORDS +</strong>
            <strong>75 LANDMARKS</strong>
          </p>
          <Link to="/recognition" className="btn btn-secondary btn-arrow btn-3d">
            Try it now
            <span className="arrow-dot"><ArrowUpRight aria-hidden="true" /></span>
          </Link>
        </div>

        {/* Tile carousel */}
        <div className="tiles rise-in rise-in-3">
          <button className="round-btn" onClick={() => stepTile(-1)} aria-label="Previous step">
            <ChevronLeft aria-hidden="true" />
          </button>

          <div className="tiles-row" role="list">
            {TILES.map((t, i) => (
              <Tilt
                as="button"
                key={t.label}
                max={14}
                role="listitem"
                className={`tile-item ${i === active ? "is-active" : ""}`}
                onClick={() => setActive(i)}
                aria-pressed={i === active}
                aria-label={`${t.label}: ${t.text}`}
              >
                <span className="bob" style={{ animationDelay: `${i * -1.05}s` }}>
                  <IconTile icon={t.icon} tone={t.tone} />
                </span>
              </Tilt>
            ))}
          </div>

          <button className="round-btn" onClick={() => stepTile(1)} aria-label="Next step">
            <ChevronRight aria-hidden="true" />
          </button>
        </div>

        <p className="tile-caption" aria-live="polite">
          <strong>{TILES[active].label}.</strong> {TILES[active].text}
        </p>

        <Sparkle size={34} className="spark spark-5" />
      </section>

      {/* ---------- How it works ---------- */}
      <section className="container">
        <div className="panel">
          <div className="panel-head">
            <h2>How It Works</h2>
            <p>Three simple steps from a hand gesture to a sentence anyone can read.</p>
          </div>

          <div className="hw-cards" ref={cardsRef} onScroll={onCardsScroll}>
            {CARDS.map(({ title, text, art: Art, featured }) => (
              <Tilt as="article" max={7} key={title.join(" ")} className={`hw-card ${featured ? "is-featured" : ""}`}>
                <div className="hw-card-top">
                  <h3>
                    {title[0]}
                    <br />
                    {title[1]}
                  </h3>
                  <Link to="/recognition" className="hw-arrow" aria-label={`${title.join(" ")}: open the translator`}>
                    <ArrowUpRight aria-hidden="true" />
                  </Link>
                </div>
                <p>{text}</p>
                <div className="pop-sm"><Art /></div>
              </Tilt>
            ))}
          </div>

          <div className="panel-foot">
            <div className="dots" aria-hidden="true">
              {CARDS.map((c, i) => (
                <i key={c.title.join()} className={i === cardIndex ? "is-active" : ""} />
              ))}
            </div>
            <div className="panel-arrows">
              <button className="text-arrow" onClick={() => scrollCards(-1)} aria-label="Previous card">
                <ArrowLeft aria-hidden="true" />
              </button>
              <button className="text-arrow" onClick={() => scrollCards(1)} aria-label="Next card">
                <ArrowRight aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* ---------- Community ---------- */}
      <section className="container">
        <div className="panel community">
          <Sparkle size={30} className="spark spark-6" />
          <Sparkle size={18} className="spark spark-7" color="var(--lilac)" />
          <Sparkle size={22} className="spark spark-8" color="var(--accent)" />

          <span className="eyebrow">Samwaad Community</span>
          <h2>
            Helps you sign freely and be heard
            <br className="br-desktop" /> by <span className="marker">everyone</span> around you
          </h2>
          <p>
            Built for Indian Sign Language users and the people they talk to every day, so every
            conversation can include everyone.
          </p>
          <Link to="/recognition" className="btn btn-primary btn-lg btn-arrow btn-3d community-cta">
            Start translating
            <span className="arrow-dot"><ArrowUpRight aria-hidden="true" /></span>
          </Link>

          <div className="community-foot">
            <span>Part of Samwaad</span>
            <span className="foot-icons" aria-hidden="true">
              <Hand /> <Captions /> <Volume2 />
            </span>
            <span>Made for ISL · 2026</span>
          </div>
        </div>
      </section>
    </main>
  );
};

export default Landing;
