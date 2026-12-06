import { useState } from 'react';
import { EmptyState } from '../components/EmptyState';

export function ChatPage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  return (
    <div className="chat-layout">
      <aside className="sidebar" aria-label="Conversation sidebar">
        <div className="sidebar-header">
          <h2>Conversations</h2>
          <button
            type="button"
            className="btn-ghost"
            aria-expanded={sidebarOpen}
            aria-controls="conversation-list"
            onClick={() => setSidebarOpen((open) => !open)}
          >
            {sidebarOpen ? 'Hide' : 'Show'}
          </button>
        </div>
        {sidebarOpen && (
          <div id="conversation-list" className="sidebar-body">
            <EmptyState
              title="No conversations yet"
              description="Your chat history will appear here."
            />
          </div>
        )}
      </aside>

      <main className="chat-main" aria-label="Chat workspace">
        <section className="messages" aria-label="Messages">
          <EmptyState
            title="No messages yet"
            description="Sign in to start a conversation."
          />
        </section>

        <form
          className="composer"
          aria-label="Message composer"
          onSubmit={(e) => e.preventDefault()}
        >
          <label htmlFor="chat-input" className="sr-only">
            Message input
          </label>
          <textarea
            id="chat-input"
            rows={2}
            disabled
            placeholder="Sign in to type a message..."
          />
          <button type="submit" className="btn-primary" disabled>
            Send
          </button>
        </form>
      </main>
    </div>
  );
}