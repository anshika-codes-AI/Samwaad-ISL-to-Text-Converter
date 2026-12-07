import "./Decor.css";

/** Four-point sparkle. Purely decorative. */
export const Sparkle = ({ size = 22, color = "var(--primary)", className = "", style, twinkle = true }) => (
  <svg
    className={`sparkle ${twinkle ? "is-twinkling" : ""} ${className}`}
    width={size}
    height={size}
    viewBox="0 0 24 24"
    aria-hidden="true"
    style={style}
  >
    <path d="M12 0C12.9 6.6 17.4 11.1 24 12 17.4 12.9 12.9 17.4 12 24 11.1 17.4 6.6 12.9 0 12 6.6 11.1 11.1 6.6 12 0Z" fill={color} />
  </svg>
);

/**
 * Glossy "clay" tile with an icon: pastel gradient, soft inner highlights and a
 * layered disc behind the icon for depth.
 * tone: "pink" | "purple" | "cyan" | "orange"
 */
export const IconTile = ({ icon: Icon, tone = "purple", size = "md", className = "" }) => (
  <span className={`icon-tile tone-${tone} size-${size} ${className}`} aria-hidden="true">
    <span className="icon-tile-disc" />
    <span className="icon-tile-dot" />
    <Icon className="icon-tile-icon" strokeWidth={2.2} />
  </span>
);
