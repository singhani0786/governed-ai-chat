
# HTTP Contract (Temporary T05 Validation Stage)

> **Security / Binding Rule:** While unauthenticated (`POST /dev/echo`), bind the API server strictly to loopback (`--host 127.0.0.1 --port 8000`), never `0.0.0.0`. Remove `/dev/echo` in T19.

## `GET /health/live`

- **Response (`200 OK`):**
  ```json
  {
    "status": "ok",
    "service": "api"
  }
  ```

## `POST /dev/echo`

Accepts a JSON object with a non-blank `text` string of `1` to `4000` characters.

- **Request:**
  ```json
  {
    "text": "hello world"
  }
  ```

- **Success Response (`200 OK`):**
  ```json
  {
    "text": "hello world",
    "request_id": "d6ed0521-205f-428c-ae46-52a0bdf5860e"
  }
  ```

- **Validation Error Responses (`422 Unprocessable Content`, no stack trace):**
  - **Missing `text` (`{}`):** `type: "missing"`, `msg: "Field required"`
  - **Whitespace-only (`{"text": "   "}`):** `type: "value_error"`, `msg: "Value error, text must not be blank or whitespace-only"`
  - **Overlong (> 4000 chars):** `type: "string_too_long"`, `msg: "String should have at most 4000 characters"`
  - **Wrong type (`{"text": 123}`):** `type: "string_type"`, `msg: "Input should be a valid string"`
  - **Malformed JSON (`{bad json`):** `type: "json_invalid"`, `msg: "JSON decode error"`

## Structured Access Log Format

Logs contain `method`, `path`, `status`, and `duration_ms` with **no raw request body**:

```json
{"method": "POST", "path": "/dev/echo", "status": 200, "duration_ms": 7.21}
```

---

# Conversation API Contract (Local Development Only — T10)

> **Stage Notice:** This stage is **local development only** (`LOCAL_DEV_PRINCIPAL=true` in `compose.yaml`). Real Entra JWT authentication replaces the temporary development principal in upcoming auth tickets.

## `POST /v1/conversations` (Nginx: `POST /api/v1/conversations`)

Optional JSON body (`title`: `1`–`100` non-blank characters; `extra="forbid"` rejects client-supplied `owner_oid` / `tenant_id`).

- **Success Response (`201 Created`):**
  ```json
  {
    "id": "452dac05-4dba-45a0-9b90-80ddfcf199a1",
    "title": "Chat One",
    "created_at": "2026-12-14T15:17:09.099290Z",
    "updated_at": "2026-12-14T15:17:09.099290Z"
  }
  ```

## `GET /v1/conversations?limit=20&cursor=...`

`limit` `1`–`50` (default `20`). Returns caller-owned rows ordered by `(updated_at DESC, id DESC)`. Empty accounts return `200 OK`.

- **Success Response (`200 OK`):**
  ```json
  {
    "items": [
      {
        "id": "46308401-42ba-48de-bb31-c41e34081236",
        "title": "Chat Three",
        "created_at": "2026-12-14T15:17:09.113126Z",
        "updated_at": "2026-12-14T15:17:09.113126Z"
      }
    ],
    "next_cursor": null
  }
  ```

## `GET /v1/conversations/{id}?limit=50&cursor=...`

`limit` `1`–`100` (default `50`). Returns the caller-owned conversation plus bounded `messages` ordered by `(sequence ASC, id ASC)`, or `404` when unknown or owned by another principal.

## Section 5 HTTP Error Envelope

```json
{
  "error": {
    "code": "not_found",
    "message": "Conversation not found.",
    "trace_id": "27b131357e5f4146ac3d662f663d4bcc"
  }
}
```



## `POST /v1/conversations/{id}/messages` (Deterministic Fixture — T11)

Accepts `text` (`1`–`4000` non-blank characters) and `client_request_id` UUID (`extra="forbid"`). Stores both the user message and a clearly labeled `[Fixture reply]` assistant message inside a completed `Turn`. Replaying the same `client_request_id` returns the existing turn without duplicating messages.

- **Request:**
  ```json
  {
    "text": "Hello fixture",
    "client_request_id": "2c8d3540-2b3b-4c6f-b2f5-f8a484003a19"
  }
  ```

- **Success Response (`200 OK`):**
  ```json
  {
    "conversation_id": "452dac05-4dba-45a0-9b90-80ddfcf199a1",
    "turn_id": "a9c1f63d-1f45-4c0a-b071-14ec7a8321b4",
    "status": "completed",
    "message": {
      "id": "e1b3794e-3a72-4a2b-9f0c-221f81d18a99",
      "turn_id": "a9c1f63d-1f45-4c0a-b071-14ec7a8321b4",
      "role": "assistant",
      "content": "[Fixture reply] Received: Hello fixture",
      "sequence": 2,
      "created_at": "2026-12-17T08:10:00Z"
    },
    "citations": [],
    "tool_calls": [],
    "trace_id": "9f10b7b6c8e04e32a17f53c1b2994410"
  }
  ```

## `GET /v1/conversations/{id}/turns/{turn_id}` & Duplicate / Retry Rules (T12)

Returns the explicit turn status (`running`, `completed`, or `failed`), optional `failure_code`, `trace_id`, and timestamps for a caller-owned conversation (`404` otherwise).

### Duplicate & Failed-Turn Retry Behavior
- **Completed replay (same `client_request_id`):** Returns the recorded `200 OK` response without re-running reply generation or inserting duplicate messages.
- **Concurrent in-flight duplicate (`status="running"`):** Returns **`409 Conflict`** (`error.code = "turn_in_progress"`). Only one `Turn` row is created.
- **Failed turn (`status="failed"`):** Reply failure records `status = "failed"` and `failure_code = "reply_failed"` (`503`) with **no invented assistant message**. Replaying the old `client_request_id` returns **`409 Conflict`** (`error.code = "turn_failed"`); retrying requires a **new** `client_request_id` UUID.

---

# Configuration, CORS & Public Info Contract (T13)

- **`GET /v1/public-info`:** Returns non-secret, non-identity runtime metadata (`{"display_name": "...", "auth_mode": "..."}`).
- **Browser API Prefix:** Browser code calls relative `/api/...` (configured via runtime `/config.json`). Nginx serves `/config.json` with `Cache-Control: no-store`.
- **CORS:** Default `CORS_ALLOW_ORIGINS` is empty (`[]`) behind single-origin Nginx (`http://localhost:8080`). Unapproved cross-origin requests do not receive `Access-Control-Allow-Origin`. Wildcard `*` is rejected at startup.


---

# Health Readiness & Standard Error Examples (T14)

## `GET /health/ready`

Runs a bounded PostgreSQL check (`connect_timeout=2`, `statement_timeout=2000ms`, `SELECT 1`):
- **Ready (`200 OK`):** `{"status": "ok", "service": "api", "checks": {"database": "ok"}}`
- **Database unavailable (`503 Service Unavailable`):** Returns Section 5 error envelope with `code: "database_unavailable"`, while `GET /health/live` continues returning `200 OK`.

## Section 5 Error Envelope Examples (`400`–`503`)

Every error uses `{"error": {"code": "...", "message": "...", "trace_id": "<32-hex>"}}`:

| HTTP Status | `error.code` | When returned |
| --- | --- | --- |
| `400` | `bad_request` | Malformed request semantics |
| `401` | `unauthorized` | Missing or unconfigured authentication |
| `403` | `forbidden` | Authenticated caller lacks permission |
| `404` | `not_found` | Unknown route or non-owned resource |
| `409` | `turn_in_progress` / `turn_failed` / `conflict` | Active duplicate turn or failed turn replay |
| `422` | `validation_error` / `invalid_cursor` | Invalid JSON, field bounds, or pagination cursor |
| `429` | `rate_limited` | User or tenant quota exceeded |
| `503` | `database_unavailable` / `reply_failed` | Database outage or failed dependency |




---

# Health Readiness & Standard Error Examples (T14)

## `GET /health/ready`

Runs a bounded PostgreSQL check (`connect_timeout=2`, `statement_timeout=2000ms`, `SELECT 1`):
- **Ready (`200 OK`):** `{"status": "ok", "service": "api", "checks": {"database": "ok"}}`
- **Database unavailable (`503 Service Unavailable`):** Returns Section 5 error envelope with `code: "database_unavailable"`, while `GET /health/live` continues returning `200 OK`.

## Section 5 Error Envelope Examples (`400`–`503`)

Every error uses `{"error": {"code": "...", "message": "...", "trace_id": "<32-hex>"}}`:

| HTTP Status | `error.code` | When returned |
| --- | --- | --- |
| `400` | `bad_request` | Malformed request semantics |
| `401` | `unauthorized` | Missing or unconfigured authentication |
| `403` | `forbidden` | Authenticated caller lacks permission |
| `404` | `not_found` | Unknown route or non-owned resource |
| `409` | `turn_in_progress` / `turn_failed` / `conflict` | Active duplicate turn or failed turn replay |
| `422` | `validation_error` / `invalid_cursor` | Invalid JSON, field bounds, or pagination cursor |
| `429` | `rate_limited` | User or tenant quota exceeded |
| `503` | `database_unavailable` / `reply_failed` | Database outage or failed dependency |