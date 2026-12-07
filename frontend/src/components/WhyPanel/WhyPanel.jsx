import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Pause, Play, Sparkles } from "lucide-react";
import { displayWord } from "../../data/dictionaryData";
import "./WhyPanel.css";

// Point layout of explanation.skeleton.frames (see backend/explain.py)
const RANGES = { body: [0, 9], left_hand: [9, 30], right_hand: [30, 51], face: [51, 71] };
const HAND = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11],
  [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]];
const BODY = [[1, 2], [1, 3], [3, 5], [2, 4], [4, 6], [1, 7], [2, 8], [7, 8]];
// Outer lips: 11 upper points left to right, then 9 lower; drawn as a closed loop
const LIPS = [...Array(11).keys(), ...[19, 18, 17, 16, 15, 14, 13, 12, 11]];
const FPS = 15;

const PART_NAME = {
  right_hand: "your right hand",
  left_hand: "your left hand",
  face: "your lips and face",
  body: "your arm and body movement"
};

function summary(exp) {
  const main = exp.parts.filter((p) => p.share >= 0.25).slice(0, 2).map((p) => PART_NAME[p.part]);
  const t = exp.timeline;
  const peak = t.indexOf(Math.max(...t)) / Math.max(1, t.length - 1);
  const when = peak < 0.34 ? "the start" : peak > 0.66 ? "the end" : "the middle";
  if (main.length === 0) return `No single part decided it; the whole movement mattered, most around ${when} of the sign.`;
  return `Mostly ${main.join(" and ")}, especially around ${when} of the sign.`;
}

function useBounds(frames) {
  return useMemo(() => {
    let x0 = 1, x1 = 0, y0 = 1, y1 = 0;
    for (const f of frames) for (const p of f) {
      if (!p) continue;
      x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]);
      y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]);
    }
    if (x1 <= x0 || y1 <= y0) return { x0: 0, y0: 0, size: 1 };
    const size = Math.max(x1 - x0, y1 - y0) * 1.15;
    return { x0: (x0 + x1) / 2 - size / 2, y0: (y0 + y1) / 2 - size / 2, size };
  }, [frames]);
}

const Skeleton = ({ frames, frame, weights }) => {
  const canvasRef = useRef(null);
  const bounds = useBounds(frames);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const css = getComputedStyle(canvas);
    const accent = css.getPropertyValue("--primary").trim() || "#6d4aff";
    const faint = css.getPropertyValue("--ink-3").trim() || "#999";
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    canvas.width = w * dpr;
    canvas.height = w * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, w);

    const pts = frames[frame] || [];
    // Mirrored, like the camera preview (selfie view)
    const at = (i) => {
      const p = pts[i];
      if (!p) return null;
      return [w - ((p[0] - bounds.x0) / bounds.size) * w, ((p[1] - bounds.y0) / bounds.size) * w];
    };

    const draw = (part, edges, offset, radius) => {
      const weight = weights[part] ?? 0;
      ctx.globalAlpha = 0.25 + 0.75 * weight;
      ctx.strokeStyle = weight > 0.05 ? accent : faint;
      ctx.fillStyle = ctx.strokeStyle;
      ctx.lineWidth = 1.5 + 2.5 * weight;
      ctx.lineCap = "round";
      for (const [a, b] of edges) {
        const p = at(offset + a), q = at(offset + b);
        if (!p || !q) continue;
        ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
      }
      if (radius) {
        const [s, e] = RANGES[part];
        for (let i = s; i < e; i++) {
          const p = at(i);
          if (!p) continue;
          ctx.beginPath(); ctx.arc(p[0], p[1], radius, 0, Math.PI * 2); ctx.fill();
        }
      }
    };

    draw("body", BODY, 0, 3);
    draw("left_hand", HAND, 9, 1.8);
    draw("right_hand", HAND, 30, 1.8);
    draw("face", LIPS.map((v, i) => [v, LIPS[(i + 1) % LIPS.length]]), 51, 0);
    ctx.globalAlpha = 1;
  }, [frames, frame, weights, bounds]);

  return <canvas ref={canvasRef} className="why-canvas" aria-label="Skeleton replay of the sign" role="img" />;
};

const WhyPanel = ({ explanation }) => {
  const [open, setOpen] = useState(true);
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(true);
  const frames = explanation.skeleton.frames;
  const n = frames.length;

  // Restart the replay for each new sign
  useEffect(() => { setFrame(0); setPlaying(true); }, [explanation]);

  useEffect(() => {
    if (!open || !playing || n === 0) return;
    const id = setInterval(() => setFrame((f) => (f + 1) % n), 1000 / FPS);
    return () => clearInterval(id);
  }, [open, playing, n]);

  const maxShare = Math.max(...explanation.parts.map((p) => p.share), 1e-6);
  const weights = Object.fromEntries(explanation.parts.map((p) => [p.part, p.share / maxShare]));
  const { agree, total, votes } = explanation.agreement;
  const others = votes.filter((v) => v !== explanation.word);

  const seek = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    setFrame(Math.min(n - 1, Math.max(0, Math.floor(((e.clientX - rect.left) / rect.width) * n))));
    setPlaying(false);
  };

  return (
    <section className="why card" aria-labelledby="why-title">
      <button className="why-head" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <span className="eyebrow" id="why-title">Why “{displayWord(explanation.word)}”?</span>
        <span className={`why-agree ${agree === total ? "all" : ""}`}
          title={others.length ? `Other votes: ${others.map(displayWord).join(", ")}` : "Every model in the ensemble chose this word"}>
          {agree}/{total} models agree
        </span>
        <ChevronDown className={`why-chevron ${open ? "open" : ""}`} aria-hidden="true" />
      </button>

      {open && (
        <div className="why-body">
          <p className="why-summary"><Sparkles aria-hidden="true" /> {summary(explanation)}</p>

          <div className="why-grid">
            <div className="why-replay">
              <Skeleton frames={frames} frame={frame} weights={weights} />
              <div className="why-timeline-row">
                <button className="icon-btn" onClick={() => setPlaying((p) => !p)} aria-label={playing ? "Pause replay" : "Play replay"}>
                  {playing ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}
                </button>
                <div className="why-timeline" onClick={seek} role="slider" aria-label="Moment in the sign"
                  aria-valuemin={1} aria-valuemax={n} aria-valuenow={frame + 1} tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "ArrowRight") { setFrame((f) => Math.min(n - 1, f + 1)); setPlaying(false); }
                    if (e.key === "ArrowLeft") { setFrame((f) => Math.max(0, f - 1)); setPlaying(false); }
                  }}>
                  {explanation.timeline.map((v, i) => (
                    <i key={i} style={{ height: `${12 + 88 * v}%`, opacity: 0.25 + 0.75 * v }}
                      className={i === frame ? "is-now" : ""} />
                  ))}
                </div>
              </div>
              <small className="why-caption">Taller bars: moments the model relied on most</small>
            </div>

            <ul className="why-parts">
              {explanation.parts.map((p) => (
                <li key={p.part}>
                  <div className="why-part-head">
                    <span>{p.label}</span>
                    <strong>{Math.round(p.share * 100)}%</strong>
                  </div>
                  <div className="why-bar"><i style={{ width: `${p.share * 100}%` }} /></div>
                  <small>
                    {p.drop < 0.01
                      ? "Not needed for this sign"
                      : p.without_it === explanation.word
                        ? `Without it: still ${displayWord(p.without_it)}, ${Math.round(p.confidence_without_it * 100)}% sure`
                        : `Without it: looks like ${displayWord(p.without_it)}`}
                  </small>
                </li>
              ))}
            </ul>
          </div>

          <p className="why-method">
            How this works: Samwaad hides each body part, and short moments of the sign, and measures how much its
            confidence in “{displayWord(explanation.word)}” drops.
          </p>
        </div>
      )}
    </section>
  );
};

export default WhyPanel;
