import { BrowserRouter, Navigate, NavLink, Route, Routes } from 'react-router-dom';
import type { RuntimeConfig } from './config/runtimeConfig';
import { ChatPage } from './pages/ChatPage';
import { LoginPage } from './pages/LoginPage';

type AppProps = {
  config: RuntimeConfig;
};

export default function App({ config }: AppProps) {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="topbar">
          <span className="brand">{config.displayName}</span>
          <nav className="topnav" aria-label="Primary navigation">
            <NavLink to="/login">Login</NavLink>
            <NavLink to="/chat">Chat</NavLink>
          </nav>
        </header>

        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<LoginPage config={config} />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
