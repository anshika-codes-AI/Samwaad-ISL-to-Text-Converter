import "./Card.css";

const Card = ({ children, className = "" }) => {
  return <div className={`app-card ${className}`}>{children}</div>;
};

export default Card;