import { getRuntimeConfig } from '../config/runtimeConfig';

export type Conversation = {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
};

export type ConversationListResponse = {
  items: Conversation[];
  next_cursor: string | null;
};

export type Message = {
  id: string;
  turn_id: string;
  role: 'user' | 'assistant' | string;
  content: string;
  sequence: number;
  created_at: string;
};

export type ConversationDetailResponse = {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  messages: Message[];
  next_cursor: string | null;
};

export type SendMessageResponse = {
  conversation_id: string;
  turn_id: string;
  status: string;
  message: Message;
  citations: unknown[];
  tool_calls: unknown[];
  trace_id: string;
};

type ApiErrorEnvelope = {
  error?: {
    code?: string;
    message?: string;
    trace_id?: string;
  };
};

export class ChatApiError extends Error {
  status: number;
  code: string;
  traceId: string | null;

  constructor(
    message: string,
    status: number,
    code = 'request_failed',
    traceId: string | null = null,
  ) {
    super(message);
    this.name = 'ChatApiError';
    this.status = status;
    this.code = code;
    this.traceId = traceId;
  }
}

async function parseError(response: Response): Promise<ChatApiError> {
  let code = 'http_error';
  let message = `Request failed (HTTP ${response.status}).`;
  let traceId: string | null = null;

  try {
    const body = (await response.json()) as ApiErrorEnvelope;
    if (body.error?.message) {
      message = body.error.message;
    }
    if (body.error?.code) {
      code = body.error.code;
    }
    if (body.error?.trace_id) {
      traceId = body.error.trace_id;
    }
  } catch {
    // Non-JSON responses (e.g. proxy 502) fall back to HTTP status message.
  }

  return new ChatApiError(message, response.status, code, traceId);
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as T;
}

function apiBase(): string {
  return getRuntimeConfig().apiBaseUrl;
}

export function listConversations(limit = 20): Promise<ConversationListResponse> {
  return requestJson<ConversationListResponse>(
    `${apiBase()}/v1/conversations?limit=${limit}`,
  );
}

export function createConversation(title?: string): Promise<Conversation> {
  const payload = title ? { title } : {};
  return requestJson<Conversation>(`${apiBase()}/v1/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function getConversation(
  conversationId: string,
  limit = 50,
): Promise<ConversationDetailResponse> {
  return requestJson<ConversationDetailResponse>(
    `${apiBase()}/v1/conversations/${conversationId}?limit=${limit}`,
  );
}

export function sendMessage(
  conversationId: string,
  text: string,
  clientRequestId: string,
): Promise<SendMessageResponse> {
  return requestJson<SendMessageResponse>(
    `${apiBase()}/v1/conversations/${conversationId}/messages`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        client_request_id: clientRequestId,
      }),
    },
  );
}