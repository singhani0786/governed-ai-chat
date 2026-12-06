import { Link } from 'react-router-dom';
import { EmptyState } from '../components/EmptyState';

export function LoginPage() {
  return (
    <main className="login-page">
      <section className="card" aria-labelledby="login-heading">
        <h1 id="login-heading">Sign in to Workspace Chat</h1>
        <EmptyState
          title="No active session"
          description="Authentication is not wired yet. Preview the shell below."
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