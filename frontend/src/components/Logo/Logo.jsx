import "./Logo.css";

// Mark: a purple squircle holding a white sparkle with an orange spark.
export const LogoMark = ({ size = 32 }) => (
  <svg className="logo-mark" width={size} height={size} viewBox="0 0 40 40" aria-hidden="true">
    <rect width="40" height="40" rx="12" fill="var(--primary)" />
    <path
      d="M19 8c.7 5.6 4.4 9.3 10 10-5.6.7-9.3 4.4-10 10-.7-5.6-4.4-9.3-10-10 5.6-.7 9.3-4.4 10-10Z"
      fill="#fff"
    />
    <circle cx="29.5" cy="10.5" r="3.5" fill="var(--accent)" />
  </svg>
);

const Logo = () => (
  <span className="logo">
    <LogoMark />
    <span className="logo-name">Samwaad</span>
  </span>
);

export default Logo;
