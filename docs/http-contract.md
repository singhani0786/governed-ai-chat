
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