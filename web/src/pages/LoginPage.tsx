import { Link } from 'react-router-dom';
import { EmptyState } from '../components/EmptyState';
import type { RuntimeConfig } from '../config/runtimeConfig';

type LoginPageProps = {
  config: RuntimeConfig;
};

export function LoginPage({ config }: LoginPageProps) {
  return (
    <main className="login-page">
      <section className="card" aria-labelledby="login-heading">
        <h1 id="login-heading">Sign in to {config.displayName}</h1>
        <EmptyState
          title="No active session"
          description={`Authentication is not wired yet. Configured redirect origin: ${config.auth.redirectOrigin}`}
        />
        <div className="login-actions">
          <button type="button" className="btn-primary" disabled>
            Sign in (coming soon)
          </button>
          <Link className="btn-secondary" to="/chat">
            Open chat shell
          </Link>
        </div>
      </section>
    </main>
  );
}
