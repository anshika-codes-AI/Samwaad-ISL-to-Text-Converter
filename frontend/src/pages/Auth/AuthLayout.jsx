import { LogoMark } from "../../components/Logo/Logo";
import "./Auth.css";

const AuthLayout = ({ children }) => (
  <main className="auth">
    <aside className="auth-aside" aria-hidden="true">
      <div className="auth-aside-inner">
        <LogoMark size={44} />
        <p className="auth-quote">
          “Samwaad” means <em>dialogue</em>. Every sign deserves to be heard.
        </p>
        <p className="auth-deva" lang="hi">संवाद</p>
      </div>
    </aside>
    <div className="auth-main">{children}</div>
  </main>
);

export default AuthLayout;
