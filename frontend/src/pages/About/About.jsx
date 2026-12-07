import { Link } from "react-router-dom";
import { ArrowRight, Brain, Camera, Grid3x3, Layers, MessageSquareText, Users } from "lucide-react";
import { VOCABULARY_SIZE } from "../../data/dictionaryData";
import "./About.css";

const PIPELINE = [
  { icon: Camera, title: "Clip", text: "A few seconds of webcam video, one sign." },
  { icon: Grid3x3, title: "Landmarks", text: "MediaPipe finds 33 body and 2 × 21 hand points in every frame." },
  { icon: Layers, title: "Sequence", text: "Points are centred on the shoulders and sampled to 32 frames." },
  { icon: Brain, title: "Model", text: "A BiLSTM with attention reads the motion and scores every word." },
  { icon: MessageSquareText, title: "Text", text: "The best word joins your transcript, with two alternatives." }
];

const About = () => (
  <main className="page about">
    <div className="container">
      <section className="about-hero">
        <span className="eyebrow">About Samwaad</span>
        <h1>
          Built so that a sign is never <em>lost in translation.</em>
        </h1>
        <p>
          Samwaad (संवाद, “dialogue”) helps people who use Indian Sign Language be understood by people
          who don't, by turning signs into text and speech on an ordinary laptop camera.
        </p>
      </section>

      <section className="about-section">
        <h2>How a sign becomes a word</h2>
        <ol className="pipeline">
          {PIPELINE.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="pipe-step">
              <span className="pipe-icon"><Icon aria-hidden="true" /></span>
              <div>
                <span className="pipe-num">Step {i + 1}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="about-section facts">
        <div className="fact card">
          <span className="fact-num">{VOCABULARY_SIZE}</span>
          <span className="fact-label">words in the current vocabulary, from greetings to emergencies</span>
        </div>
        <div className="fact card">
          <span className="fact-num">75</span>
          <span className="fact-label">body and hand landmarks tracked in every frame</span>
        </div>
        <div className="fact card">
          <span className="fact-num">Top 3</span>
          <span className="fact-label">suggestions with every result, so mistakes are one tap to fix</span>
        </div>
      </section>

      <section className="about-section honest card">
        <span className="honest-icon"><Users aria-hidden="true" /></span>
        <div>
          <h2>Where it is today</h2>
          <p>
            The current model was trained on a custom dataset recorded by four signers. It recognises
            single words, not full sentences, and works best with good light, a plain background, and
            your upper body and both hands in view. A larger dataset with more signers is in progress,
            which should make it more reliable for people it hasn't seen before.
          </p>
        </div>
      </section>

      <section className="about-cta">
        <h2>See it for yourself</h2>
        <div className="about-cta-actions">
          <Link to="/recognition" className="btn btn-primary btn-lg">
            Open the translator <ArrowRight aria-hidden="true" />
          </Link>
          <Link to="/dictionary" className="btn btn-secondary btn-lg">Browse signs</Link>
        </div>
      </section>
    </div>
  </main>
);

export default About;
