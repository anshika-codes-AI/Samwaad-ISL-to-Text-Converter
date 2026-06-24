import "./About.css";

const About = () => {
  return (
    <div className="about-page">
      <section className="about-hero">
        <p className="panel-kicker">About Samwaad</p>
        <h1>AI-powered Indian Sign Language recognition system.</h1>
        <p>
          Samwaad translates Indian Sign Language gestures into text using
          computer vision, MediaPipe landmarks, and a BiLSTM attention model.
        </p>
      </section>

      <section className="about-grid">
        <div className="about-card">
          <h3>Purpose</h3>
          <p>
            Samwaad is designed to reduce communication barriers for people who
            use Indian Sign Language by converting signs into readable text and
            speech.
          </p>
        </div>

        <div className="about-card">
          <h3>Dataset</h3>
          <p>
            The current system is trained on a custom 92-word ISL dataset with
            multiple samples per class and landmark-based preprocessing.
          </p>
        </div>

        <div className="about-card">
          <h3>Model</h3>
          <p>
            The recognition engine uses MediaPipe Holistic landmarks followed by
            a BiLSTM + Attention neural network for word-level classification.
          </p>
        </div>

        <div className="about-card">
          <h3>Pipeline</h3>
          <p>
            Webcam video → landmark extraction → normalization → 32-frame
            sequence → model prediction → text transcript.
          </p>
        </div>
      </section>

      <section className="tech-section">
        <h2>System Features</h2>

        <div className="feature-list">
          <span>Live Camera Recognition</span>
          <span>Top-3 Suggestions</span>
          <span>Confidence Scoring</span>
          <span>Transcript Builder</span>
          <span>Speech Output</span>
          <span>Saved Session History</span>
          <span>Auto Mode</span>
          <span>FastAPI Backend</span>
        </div>
      </section>
    </div>
  );
};

export default About;