import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { dictionarySigns, categories, alphabets } from "../../data/dictionaryData";
import "./Dictionary.css";

const Dictionary = () => {
  const navigate = useNavigate();

  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState("All");
  const [activeLetter, setActiveLetter] = useState("All");
  const [selectedSign, setSelectedSign] = useState(null);

  const filteredSigns = useMemo(() => {
    return dictionarySigns.filter((sign) => {
      const matchesSearch =
        sign.word.toLowerCase().includes(search.toLowerCase()) ||
        sign.category.toLowerCase().includes(search.toLowerCase());

      const matchesCategory =
        activeCategory === "All" || sign.category === activeCategory;

      const matchesLetter =
        activeLetter === "All" || sign.word.startsWith(activeLetter);

      return matchesSearch && matchesCategory && matchesLetter;
    });
  }, [search, activeCategory, activeLetter]);

  const handlePractice = () => {
    if (!selectedSign) return;

    navigate("/recognition", {
      state: {
        targetSign: selectedSign.word
      }
    });
  };

  return (
    <div className="dictionary-page">
      <section className="dictionary-hero">
        <p className="panel-kicker">Learn ISL</p>
        <h1>Sign Language Dictionary</h1>
        <p>
          Search by word, alphabet, or category to explore Indian Sign Language gestures.
        </p>
      </section>

      <section className="dictionary-toolbar">
        <div className="dictionary-search">
          <span>🔍</span>

          <input
            type="text"
            placeholder="Search signs, words, or categories..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="category-filters">
          {categories.map((category) => (
            <button
              key={category}
              className={activeCategory === category ? "active" : ""}
              onClick={() => setActiveCategory(category)}
            >
              {category}
            </button>
          ))}
        </div>
      </section>

      <section className="alphabet-filter">
        {alphabets.map((letter) => (
          <button
            key={letter}
            className={activeLetter === letter ? "active" : ""}
            onClick={() => setActiveLetter(letter)}
          >
            {letter}
          </button>
        ))}
      </section>

      <section className="dictionary-grid">
        {filteredSigns.length === 0 ? (
          <p className="dictionary-empty">No signs found.</p>
        ) : (
          filteredSigns.map((sign) => (
            <article className="sign-card" key={sign.word}>
              <div className="sign-card-header">
                <h3>{sign.word}</h3>
                <span>{sign.category}</span>
              </div>

              <div className="sign-video-box">
                <video
                  src={sign.video}
                  muted
                  loop
                  playsInline
                  autoPlay
                />

                <p>Gesture Preview</p>
              </div>

              <p className="sign-description">
                {sign.description}
              </p>

              <button onClick={() => setSelectedSign(sign)}>
                View Sign
              </button>
            </article>
          ))
        )}
      </section>

      {selectedSign && (
        <div
          className="sign-modal-overlay"
          onClick={() => setSelectedSign(null)}
        >
          <div
            className="sign-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="modal-close"
              onClick={() => setSelectedSign(null)}
            >
              ×
            </button>

            <p className="panel-kicker">
              {selectedSign.category}
            </p>

            <h2>{selectedSign.word}</h2>

            <video
              src={selectedSign.video}
              controls
              autoPlay
              loop
              className="modal-video"
            />

            <p>{selectedSign.description}</p>

            <button
              className="practice-btn"
              onClick={handlePractice}
            >
              Practice This Sign
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default Dictionary;