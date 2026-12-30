import { useEffect, useRef, useState } from 'react';
import type { FormEvent, KeyboardEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  ChatApiError,
  createConversation,
  getConversation,
  listConversations,
  sendMessage,
} from '../api/chatClient';
import type { Conversation, Message } from '../api/chatClient';
import { EmptyState } from '../components/EmptyState';

type PendingTurn = {
  conversationId: string;
  text: string;
  clientRequestId: string;
};

function getErrorText(err: unknown): string {
  if (err instanceof ChatApiError) {
    return err.traceId ? `${err.message} (trace_id: ${err.traceId})` : err.message;
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return 'Unexpected network error. Please try again.';
}

export function ChatPage() {
  const [, setSearchParams] = useSearchParams();
  const inFlightRef = useRef(false);

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loadingList, setLoadingList] = useState(true);
  const [creatingChat, setCreatingChat] = useState(false);
  const [listError, setListError] = useState<string | null>(null);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);
  const [pendingTurn, setPendingTurn] = useState<PendingTurn | null>(null);

  async function loadMessages(conversationId: string) {
    setLoadingMessages(true);
    setLoadError(null);
    try {
      const detail = await getConversation(conversationId);
      setMessages(detail.messages);
    } catch (err) {
      setLoadError(getErrorText(err));
    } finally {
      setLoadingMessages(false);
    }
  }

  async function refreshConversations() {
    setLoadingList(true);
    setListError(null);
    try {
      const data = await listConversations();
      setConversations(data.items);
    } catch (err) {
      setListError(getErrorText(err));
    } finally {
      setLoadingList(false);
    }
  }

  useEffect(() => {
    let cancelled = false;
    const requestedId = new URLSearchParams(window.location.search).get('c');

    listConversations()
      .then((data) => {
        if (cancelled) {
          return;
        }
        setConversations(data.items);
        if (data.items.length > 0) {
          const matched = requestedId
            ? data.items.find((item) => item.id === requestedId)
            : undefined;
          const initialId = matched ? matched.id : data.items[0].id;
          setSelectedId(initialId);
          setSearchParams({ c: initialId }, { replace: true });
          void loadMessages(initialId);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setListError(getErrorText(err));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoadingList(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [setSearchParams]);

  function handleSelectConversation(conversationId: string) {
    if (sending || inFlightRef.current) {
      return;
    }
    setSelectedId(conversationId);
    setSearchParams({ c: conversationId }, { replace: true });
    setSendError(null);
    setPendingTurn(null);
    void loadMessages(conversationId);
  }

  async function handleNewConversation() {
    if (creatingChat || sending || inFlightRef.current) {
      return;
    }
    setCreatingChat(true);
    setListError(null);
    try {
      const title = `Chat ${conversations.length + 1}`;
      const created = await createConversation(title);
      setConversations((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setSearchParams({ c: created.id }, { replace: true });
      setMessages([]);
      setLoadError(null);
      setSendError(null);
      setPendingTurn(null);
    } catch (err) {
      setListError(getErrorText(err));
    } finally {
      setCreatingChat(false);
    }
  }

  async function submitMessage() {
    const trimmed = draft.trim();
    if (!selectedId || !trimmed || sending || inFlightRef.current) {
      return;
    }

    inFlightRef.current = true;
    const requestId =
      pendingTurn &&
      pendingTurn.conversationId === selectedId &&
      pendingTurn.text === trimmed
        ? pendingTurn.clientRequestId
        : crypto.randomUUID();

    setPendingTurn({
      conversationId: selectedId,
      text: trimmed,
      clientRequestId: requestId,
    });
    setSending(true);
    setSendError(null);

    try {
      const result = await sendMessage(selectedId, trimmed, requestId);
      const userMessage: Message = {
        id: `user-${result.turn_id}`,
        turn_id: result.turn_id,
        role: 'user',
        content: trimmed,
        sequence: result.message.sequence - 1,
        created_at: result.message.created_at,
      };
      setMessages((prev) => {
        const hasAssistant = prev.some((m) => m.id === result.message.id);
        if (hasAssistant) {
          return prev;
        }
        return [...prev, userMessage, result.message];
      });
      setDraft('');
      setPendingTurn(null);
    } catch (err) {
      if (
        err instanceof ChatApiError &&
        (err.code === 'reply_failed' || err.code === 'turn_failed')
      ) {
        // Recorded failed turns require a fresh client_request_id on retry.
        setPendingTurn(null);
      }
      setSendError(getErrorText(err));
    } finally {
      inFlightRef.current = false;
      setSending(false);
    }
  }

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitMessage();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      void submitMessage();
    }
  }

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
            <div className="sidebar-actions">
              <button
                type="button"
                className="btn-primary btn-full"
                onClick={() => void handleNewConversation()}
                disabled={creatingChat || sending}
              >
                {creatingChat ? 'Creating...' : '+ New chat'}
              </button>
            </div>

            {listError && (
              <div className="inline-error" role="alert">
                <span>{listError}</span>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => void refreshConversations()}
                >
                  Retry
                </button>
              </div>
            )}

            {loadingList ? (
              <p className="muted" role="status">
                Loading conversations...
              </p>
            ) : conversations.length === 0 ? (
              <EmptyState
                title="No conversations yet"
                description="Click + New chat to start one."
              />
            ) : (
              <ul className="conv-list">
                {conversations.map((conv) => (
                  <li key={conv.id}>
                    <button
                      type="button"
                      className="conv-item"
                      aria-current={conv.id === selectedId ? 'true' : undefined}
                      disabled={sending}
                      onClick={() => handleSelectConversation(conv.id)}
                    >
                      {conv.title ?? 'Untitled chat'}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </aside>

      <main className="chat-main" aria-label="Chat workspace">
        <section className="messages-panel" aria-label="Messages">
          {!selectedId ? (
            <div className="messages-center">
              <EmptyState
                title="No conversation selected"
                description="Create or choose a conversation in the sidebar."
              />
            </div>
          ) : loadingMessages ? (
            <div className="messages-center">
              <p className="muted" role="status">
                Loading messages...
              </p>
            </div>
          ) : loadError ? (
            <div className="messages-center">
              <div className="inline-error" role="alert">
                <span>{loadError}</span>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => void loadMessages(selectedId)}
                >
                  Retry
                </button>
              </div>
            </div>
          ) : messages.length === 0 && !sending ? (
            <div className="messages-center">
              <EmptyState
                title="No messages yet"
                description="Type a message below and press Enter to receive a fixture reply."
              />
            </div>
          ) : (
            <div className="messages-scroll">
              {messages.map((msg) => (
                <article
                  key={msg.id}
                  className={
                    msg.role === 'user'
                      ? 'msg-card msg-user'
                      : 'msg-card msg-assistant'
                  }
                >
                  <div className="msg-meta">
                    <strong>
                      {msg.role === 'user' ? 'You' : 'Fixture assistant'}
                    </strong>
                    {msg.role !== 'user' && (
                      <span className="fixture-badge">Fixture</span>
                    )}
                  </div>
                  <p className="msg-content">{msg.content}</p>
                </article>
              ))}
              {sending && (
                <p className="loading-status" role="status">
                  Waiting for fixture reply...
                </p>
              )}
            </div>
          )}
        </section>

        {sendError && (
          <div className="inline-error composer-error" role="alert">
            <span>Failed to send: {sendError}</span>
            <button
              type="button"
              className="btn-ghost"
              onClick={() => void submitMessage()}
              disabled={sending}
            >
              Retry
            </button>
          </div>
        )}

        <form
          className="composer"
          aria-label="Message composer"
          onSubmit={handleFormSubmit}
        >
          <div className="composer-field">
            <label htmlFor="chat-input" className="sr-only">
              Message input
            </label>
            <textarea
              id="chat-input"
              rows={2}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={!selectedId || sending}
              placeholder={
                selectedId
                  ? 'Type a message (Enter to send, Shift+Enter for newline)...'
                  : 'Create or select a conversation first...'
              }
            />
          </div>
          <button
            type="submit"
            className="btn-primary"
            disabled={!selectedId || sending || !draft.trim()}
          >
            {sending ? 'Sending...' : 'Send'}
          </button>
        </form>
      </main>
    </div>
  );
}