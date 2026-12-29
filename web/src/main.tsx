import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.tsx';
import { loadRuntimeConfig } from './config/runtimeConfig.ts';
import './index.css';

const rootEl = document.getElementById('root')!;

loadRuntimeConfig()
  .then((config) => {
    createRoot(rootEl).render(
      <StrictMode>
        <App config={config} />
      </StrictMode>,
    );
  })
  .catch((err: unknown) => {
    const message =
      err instanceof Error ? err.message : 'Unable to load runtime configuration.';
    createRoot(rootEl).render(
      <main className="login-page">
        <section className="card" role="alert">
          <h1>Configuration error</h1>
          <p className="muted">{message}</p>
        </section>
      </main>,
    );
  });
