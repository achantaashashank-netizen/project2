import { Link, useLocation } from 'react-router-dom';
import './Layout.css';

interface LayoutProps {
  children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const location = useLocation();

  return (
    <div className="layout">
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">🏀</span>
            <span className="logo-text">NBA Bracket Predictor</span>
          </div>
          <nav className="nav">
            <Link
              to="/"
              className={`nav-link ${location.pathname === '/' ? 'active' : ''}`}
            >
              Dashboard
            </Link>
            <Link
              to="/bracket"
              className={`nav-link ${location.pathname === '/bracket' ? 'active' : ''}`}
            >
              Bracket
            </Link>

            <Link
              to="/ml-bracket"
              className={`nav-link ${location.pathname === '/ml-bracket' ? 'active' : ''}`}
            >
              ML Bracket
            </Link>
          </nav>
        </div>
      </header>
      <main className="main">{children}</main>
      <footer className="footer">
        <p>Powered by Claude AI · Live data from NBA.com &amp; ESPN · 2025-26 Season</p>
      </footer>
    </div>
  );
}
