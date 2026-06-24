import { Link } from "react-router-dom";
import "./Landing.css";

const Landing = () => {
  return (
    <main className="landing-page">
      <section className="landing-hero">
        <p className="landing-kicker">
          Indian Sign Language Recognition Platform
        </p>

        <h1>Samwaad</h1>

        <div className="landing-pill">
          Real-time Indian Sign Language Recognition
        </div>

        <div className="landing-subtitle">
          Translate Indian Sign Language into text instantly using live gesture recognition.
        </div>

        <Link to="/recognition" className="landing-btn">
          Get Started
        </Link>
      </section>
    </main>
  );
};

export default Landing;