# Governed AI Chat: Build and Learn

## 1. Start here

Build a small web application where a person signs in with Microsoft Entra ID, chats with a language model, and gets help from three tools: private-document retrieval, current weather and web search. The MCP server must verify which user requested a tool. A mentor must be able to trace a tool result back to that verified user.

This is a learning project for a developer who has watched tutorials but needs practice connecting software systems. Start at T01. Complete one ticket and its explanation before taking the next. You are building the software; this handbook deliberately supplies contracts and tests rather than a finished implementation.

The core delivery is a text-chat application. “GenAI” and “RAG” are the interpretations of the terms in the brief. Speech input/output is optional after the core release. Current weather is the initial weather capability; historical weather and forecasts are outside this release.

Allow eight weeks at about 22-24 focused hours per week: 139 ticket hours, eight one-hour mentor reviews, and 29-45 hours for integration problems and catch-up. The ticket estimates include the short reading, isolation lab, implementation, checks and reflection. These are planning time boxes, not a promise that every unfamiliar integration takes two hours. At ten hours per week, plan roughly 18-20 weeks. A four-to-six-week deadline would require substantially more weekly availability or reduced scope.

Use four roughly three-hour weekday sessions, one longer weekend build session and a short mentor review, adjusted to your availability. Stop after a useful small result. Keep one ticket in progress. The authentication milestone is intentionally light on extra features because it contains the hardest new concepts.

The application code and self-hosted components use open-source tools. Entra ID and GitHub are hosted proprietary services required by the brief; a literally 100% open-source service stack would conflict with those requirements. No paid LLM or paid search API is required. The existing VPS is an assumption, not an item to purchase. Weather uses a free noncommercial external service with attribution; search still relies on external engines. Record applicable licenses and provider terms rather than assuming “free” means no conditions. See [Open-Meteo terms](https://open-meteo.com/en/terms) and [Redis licensing](https://redis.io/legal/licenses/).

### What to do today

1. Read sections 1-4, then open T01. Do not study every technology first.
2. Complete T01 and T02. Ask your mentor to resolve tenant access and VPS capacity immediately.
3. Make one small pull request for each ticket. Put its learning note and verification evidence in that PR.
4. Use the PDF to read, HANDBOOK.md to edit, and the individual ticket files to create GitHub issues. CSV is an index; GitHub does not natively import these issue bodies from CSV.

### How to use AI, search and tutorials

Spend 15 minutes trying to explain the problem before asking for help. Read only the documentation needed for the current ticket, usually 15-25 minutes. Ask AI for an explanation, example or debugging hypothesis. If you use generated code, explain each changed function, run it and change one behavior yourself. Do not request the entire project in one prompt.

For each ticket, answer the two previous-knowledge questions before starting. “I do not know yet” is useful evidence: spend up to 20 minutes on the isolation lab, then answer again. On completion, answer the two after-task questions without notes, perform the transfer exercise and write a 5-10-line reflection. If you cannot explain the change or demonstrate the negative case, the ticket is still in progress.

Time-box rule: after 30 minutes blocked on one issue, write what you expected, what happened, the smallest reproduction and two hypotheses. Consult one primary source, then ask the mentor for a focused review. At the ticket time limit, preserve the working branch, record the remaining problem and use the weekly buffer. Split unfinished work into a named follow-up. Do not silently skip a prerequisite or weaken security to hit a date.

## 2. The finished product

The app has a login page, an authenticated chat portal, private-document controls and a restricted audit view. It supports two ordinary test users A/B and one mentor auditor. A third denied-role account is useful; if unavailable, combine real role-removal tests with synthetic-token authorization tests and record which were used.

| ID | Required behavior | Verified by |
| --- | --- | --- |
| R01 | Signed-out navigation to /chat leads to /login; direct protected API calls are denied | T16-T19, UAT-01/02 |
| R02 | The portal shows the signed-in account, conversation history and a working composer | T11-T19 |
| R03 | Ordinary questions use the LLM with zero MCP tools/call executions | T23/T28, UAT-05 |
| R04 | The model can request exactly knowledge_search, weather_current and web_search | T24-T35 |
| R05 | Tool arguments are validated; code enforces permissions and limits | T27/T28/T40-T42 |
| R06 | Private documents and conversations are isolated by tenant and owner | T19/T30/T33/T52 |
| R07 | MCP independently verifies user identity and records user plus calling application | T20/T21/T36 |
| R08 | Tool use, failures and cache hits are auditable and correlated across services | T36-T39 |
| R09 | PostgreSQL stores durable state; Redis implements weather caching and shared rate limits | T08/T09/T32/T39/T40 |
| R10 | Separate Docker images deploy to the existing VPS through GitHub Actions | T43-T49 |
| R11 | HTTPS, backup/restore, rollback and operational instructions are demonstrated | T45-T55 |
| R12 | Every ticket includes a learning note, evidence, questions and transfer exercise | Every ticket |

Non-goals for the first release: user passwords stored by the app, public sign-up, multi-tenant SaaS, shared documents, arbitrary URL ingestion, PDF/OCR parsing, autonomous write tools, Kubernetes, a message broker, a separate authentication microservice, payment features and a new domain name. No raw chain-of-thought display or storage is needed. Show tool activity and source evidence instead.

The UI should feel familiar: a left sidebar with New chat, conversation titles and Documents; a central message list; a bottom composer; the account and Sign out action; expandable completed tool cards; clickable source citations; clear loading/empty/error states. The auditor gets an Audit link only when permitted. Keyboard access, readable contrast and a narrow-screen layout are required. Token-by-token streaming is an optional improvement after the core release.

## 3. Architecture and ownership

Use one GitHub monorepo with three application services. “Microservices” here means separate processes, images, contracts and ownership boundaries on one VPS. A single VPS is not a highly available cluster. Do not create a service for every function.

```mermaid
flowchart TD
  B["Browser / React"] --> W["Nginx / HTTPS by IP"]
  B --> E["Microsoft Entra ID"]
  W --> A["Chat API / FastAPI"]
  A -->|"OBO"| E
  A -->|"Tools token B"| M["FastAPI + MCP tools"]
  A --> P["PostgreSQL: app_db / tools_db"]
  M --> P
  A --> R["Redis: cache / limits / leases"]
  M --> R
  A --> O["Ollama: chat / embeddings"]
  M --> O
  M --> S["SearXNG"]
  M --> F["Open-Meteo"]
```

| Component | Technology | Responsibility and boundary |
| --- | --- | --- |
| web | React, TypeScript, Vite, Nginx | Serve the SPA, terminate browser HTTPS, proxy /api; hold no client secret |
| api | FastAPI, SQLAlchemy, Alembic, MSAL Python | Validate Chat tokens, enforce chat ownership, store turns/history, call the LLM, obtain delegated Tools tokens and orchestrate MCP |
| mcp_tools | FastAPI with mounted FastMCP HTTP app | Validate Tools tokens, expose three tools, own private documents/vectors/audit and provider adapters |
| postgres | PostgreSQL plus pgvector | One instance, two logical databases and separate runtime credentials; no cross-service SQL access |
| redis | Redis 8, AGPLv3 option | Public weather cache, atomic user rate limits and short-lived admission leases |
| ollama | Ollama with pinned Qwen/Nomic models | Self-host chat generation and embeddings; private port only |
| searxng | Self-hosted SearXNG | Return normalized web search results; private JSON API |
| Entra ID | Microsoft identity provider | Authenticate people and issue distinct resource access tokens |
| GitHub/GHCR | Repository, Actions and image registry | Review, checks, publish images and deploy reviewed artifacts |

Use current mutually compatible stable package releases at kickoff, lock them and record a version manifest. Do not substitute “latest” for a release version. FastMCP APIs and MCP protocol revisions evolve: use a matched client/server SDK, negotiate the supported protocol and test the actual pinned version. The MCP app is mounted into FastAPI; an ordinary REST endpoint with a name like /mcp is not enough. See [FastMCP mounting guidance](https://gofastmcp.com/docs/integrations/fastapi).

Start the CPU-only capacity trial with a mentor estimate of 4 vCPU, 16 GiB RAM and 40 GiB free disk. This is a suggested test baseline, not a guaranteed minimum or a request to buy a server. Keep model context at 4,096 tokens and output at 512 tokens initially. Measure the existing VPS in T22. Try a smaller tested tool-capable model or a mentor-hosted Ollama endpoint if the host is inadequate; document that deployment exception. Do not silently replace the model with a paid provider. The [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B) and [Nomic model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) identify the chosen model licenses.

### Repository layout

| Path | Contents |
| --- | --- |
| web/ | React source, tests, public runtime-config template, Nginx configuration, Dockerfile |
| services/api/ | Routes, auth, policies, orchestration, adapters, repositories, migrations and tests |
| services/mcp_tools/ | FastAPI host, MCP registry, verified principal, tools, provider adapters, document/audit repositories, migrations and tests |
| packages/contracts/ | Versioned JSON examples/schemas and cross-service contract fixtures; no shared database models |
| infra/ | Production Compose, host templates, migration/deploy/backup/restore scripts |
| docs/adr/ | Small architecture decision records with context, decision and consequence |
| docs/learning/ | One reflection file per ticket |
| docs/runbooks/ | Setup, deploy, rollback, restore, certificate renewal and troubleshooting |
| tests/e2e/ and tests/fixtures/ | Browser journeys, test keys/JWKS fixtures and synthetic data |
| .github/workflows/ | PR checks, trusted image publication and controlled deployment |

Within a service, keep route/protocol handling separate from business functions and external adapters. A tool should call a testable weather/search/retrieval function. Do not hide orchestration behind a large agent framework during the first build; implement a short explicit loop. A shared Principal type or tiny contract module is acceptable. A shared ORM model that lets both services query each other’s data is not.

## 4. Entra authentication, authorization and delegated identity

Use a single workforce tenant and authorization code flow with PKCE in the SPA. The browser acquires access token A for Chat. Chat verifies it, then uses MSAL on-behalf-of (OBO) to obtain token B for Tools. MCP verifies B independently. Microsoft describes this separate downstream-token exchange in its [OBO documentation](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow).

```mermaid
sequenceDiagram
  participant S as React / MSAL
  participant E as Entra ID
  participant A as Chat API
  participant M as MCP / Tools
  S->>E: Sign in with PKCE; request Chat scope
  E-->>S: Token A, audience Chat
  S->>A: Bearer A
  A->>A: Validate user, scope, role, client
  A->>E: OBO: A plus backend credential
  E-->>A: Token B, audience Tools
  A->>M: Bearer B plus tool call
  M->>M: Verify B; audit tid/oid and azp
  M-->>A: Structured tool result
  A-->>S: Grounded answer and safe tool summary
```

| Registration | Configure | Keep secret? |
| --- | --- | --- |
| Governed Chat SPA | Single tenant; SPA platform; exact /auth/callback URI; delegated api://CHAT_API_CLIENT_ID/access_as_user permission | Client/tenant IDs are public; no secret |
| Governed Chat API | Expose access_as_user; request v2 access tokens; user roles Chat.User and Chat.Auditor; add delegated Tools permission | Backend-only confidential-client credential for OBO |
| Governed Tools API | Expose tools.access; request v2 access tokens; user roles Tools.User and Tools.Auditor | Token verification uses public JWKS; no token-issuing secret needed |

The SPA requests the explicit Chat scope. Chat uses api://TOOLS_API_CLIENT_ID/.default for OBO after the administrator grants its delegated tools.access permission. Consent and user roles are separate steps. Do not assume an existing Microsoft Graph permission authorizes either custom API. Use the tenant-specific authority rather than common/organizations. Assign A/B Chat.User and Tools.User directly on the respective enterprise applications. Assign the auditor both ordinary roles plus Chat.Auditor and Tools.Auditor. Configure roles for users/groups, not application-only access. No group-licensing dependency is required for these direct test-user assignments. See [app-role setup](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps).

Both APIs validate signatures using trusted tenant OIDC metadata/JWKS, an explicit accepted algorithm, issuer, validity period, tenant, audience and delegated scopes. For the project’s v2 tokens, expected aud is the resource API’s client-ID GUID, not the api:// scope URI. Validate the allowed calling application through azp: SPA for Chat, Chat API for Tools. Use a maintained JWT library; never implement signature verification yourself. [Microsoft claim-validation guidance](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation) distinguishes the audience, tenant, subject and client actor.

Construct Principal only after validation: tenant_id from tid, user_oid from oid, client_id from azp, granted scopes from scp and assigned user roles from roles. Use (tid, oid) for durable ownership. The name/email shown in the portal is a display attribute. It is not an authorization key. Token A and B should represent the same (tid, oid); do not require sub to match across applications.

| Operation | Chat check | Tools check |
| --- | --- | --- |
| Own chat and normal LLM answer | Valid Chat token, access_as_user, Chat.User, allowed SPA | No tool execution |
| Invoke any of the three read tools | Same Chat checks | Valid Tools token, tools.access, Tools.User, allowed Chat API |
| Upload/list/delete/read private document | Chat.User; proxy using OBO | Tools.User; owner/tenant check on each operation |
| View own per-turn tool summaries | Chat.User; conversation owner | Only summaries correlated to that user/turn |
| Read cross-user audit metadata | Chat.User plus Chat.Auditor | Tools.User plus Tools.Auditor |

MCP must not trust X-User-ID, a model argument or an app-only token as a substitute for a delegated user token. Keep both user and application attribution: “user oid A, via client Chat API.” The user’s requirement means the user identity must be independently verifiable; removing the application identity would lose useful evidence.

Create the MCP client per request, or use a design with strictly isolated per-user auth state. Never mutate the Authorization header of a shared global client. The initial implementation may acquire B per request through an in-memory MSAL cache; Redis token caching is outside scope. Never put tokens in logs, database audit rows, prompts or source control. Health and metadata responses contain no identity detail.

MCP HTTP authorization includes discovery metadata and bearer-token challenges. Publish protected-resource metadata, validate the requested resource locally and use the tenant discovery document. This is a preregistered first-party client with Entra OBO; general-purpose third-party client onboarding/dynamic registration is outside scope. Do not claim universal MCP OAuth interoperability. The [MCP authorization specification](https://modelcontextprotocol.io/specification/latest/basic/authorization) is the standard reference; FastMCP’s [external token verifier](https://gofastmcp.com/docs/servers/auth/token-verification) is an implementation component, not automatic proof of protocol compliance. Test discovery/challenge behavior at the HTTP boundary. Do not forward either token to weather, search or the LLM.

Entra role/consent changes may require a newly acquired token before claims change. Sign-out clears app state and MSAL account state; it does not retroactively revoke every access token already issued. Keep access-token lifetimes/provider policy intact and document the limitation.

## 5. Interfaces and concrete contracts

Browser API URLs start with /api. The FastAPI application itself exposes /v1/... and /health/... without /api. In development Nginx location /api/ proxies to http://api:8000/ with the trailing slash that strips the prefix. In production use https://api:8443/ with CA verification; Chat calls https://mcp_tools:8443/mcp. SPA fallback applies only to frontend routes, never to an API 404. In development, Vite may proxy the same /api path. Use a single browser origin in production; do not permit arbitrary CORS origins. Use the Compose origin http://localhost:8080 as the canonical local Entra development origin once login is introduced, and register its exact callback.

Inside a container, the service listens on its container interface, usually 0.0.0.0. Restrict exposure through host port bindings and private networks. Binding an API to 127.0.0.1 inside its container would prevent another container from reaching it.

| Service | Container listener | Host publication |
| --- | --- | --- |
| web | Development HTTP 8080; production HTTPS 8443 | Development 127.0.0.1:8080; production intended IP:443 |
| api | Development HTTP 8000; production HTTPS 8443 | None; reached through Nginx |
| mcp_tools | Development HTTP 8001; production HTTPS 8443 | None; reached by Chat or controlled test client |
| PostgreSQL / Redis | 5432 / 6379 | None |
| Ollama / SearXNG | 11434 / 8080 on separate containers | None |

The SSH fallback adds a separate loopback-only web HTTP listener on VPS 127.0.0.1:8080. It does not expose API/MCP or weaken their production TLS verification.

### HTTP API

| Method and upstream path | Input / result | Authorization |
| --- | --- | --- |
| GET /health/live | Minimal process status | Anonymous |
| GET /health/ready | Bounded checks of required dependencies; 200 or 503 | Anonymous, minimal details |
| GET /v1/me | Safe name, tenant/user labels and effective UI capabilities | Chat user |
| POST /v1/conversations | Optional title, 1-100 characters; returns 201 and conversation | Chat user |
| GET /v1/conversations | limit 1-50, default 20; opaque cursor; returns items/next_cursor | Own rows only |
| GET /v1/conversations/{id} | Conversation plus bounded message page, default 50/max 100 | Own resource or 404 |
| POST /v1/conversations/{id}/messages | text 1-4000 characters; client_request_id UUID; final response | Own resource |
| GET /v1/conversations/{id}/turns/{turn_id} | running/completed/failed turn and safe tool summaries | Own resource |
| POST /v1/documents | Multipart UTF-8 .txt/.md, max 32 KiB; returns ID/status | Chat to Tools OBO |
| GET /v1/documents | Bounded list of caller documents/status | Chat to Tools OBO |
| GET /v1/documents/{id}/chunks/{chunk_id} | Exact citation snippet; never a filesystem path | Owner enforced at Tools |
| DELETE /v1/documents/{id} | 204; cascades indexed chunks | Owner enforced at Tools |
| GET /v1/audit | User/tool/time filters; bounded metadata, limit 1-100 | Both auditor roles |

Tools serves matching document/audit administration routes under /internal/v1/... on its private port. Chat proxies these with B and never connects to tools_db. All three model-visible tools are on /mcp. Health, document CRUD and audit REST routes are separate from the tool registry and use explicit route authentication. “Internal” is a routing label, not an authorization mechanism.

Readiness checks database access and, once used for admission, Redis availability. API also checks bounded MCP/Ollama reachability and required model presence without generating a response. Tools checks its DB and required embedding/search service reachability; a blocked remote search engine does not take down all chat. Mark optional external provider degradation separately. Liveness only confirms the process can serve a request. These endpoints do not disclose credentials or dependency topology publicly.

Example final message response contract:

```json
{
  "conversation_id": "uuid",
  "turn_id": "uuid",
  "status": "completed",
  "message": {"id": "uuid", "role": "assistant", "content": "The policy allows 3 days. [D1]"},
  "citations": [{"label": "D1", "document_id": "uuid", "chunk_id": "uuid", "title": "Synthetic leave policy"}],
  "tool_calls": [{"id": "uuid", "name": "knowledge_search", "status": "success", "duration_ms": 48, "cache_hit": false}],
  "trace_id": "32-hex-character trace ID"
}
```

HTTP error envelope: {"error":{"code":"rate_limited","message":"Please try again shortly.","trace_id":"..."}}. Use 401 for invalid/missing authentication, 403 for valid identity without permission, 404 for unknown/non-owned resources, 409 for an active conflicting turn, 413 for oversized input, 422 for invalid values, 429 for a quota and 503 for required dependency/admission/audit unavailability. A completed replay returns the existing result. An active replay returns 409 with the existing turn ID. Failed turns require an explicit new request ID to try again; the old request returns its recorded failure and never silently reexecutes.

MCP uses protocol JSON-RPC errors and tool error results, not the REST error envelope inside its protocol framing. Missing/invalid bearer credentials are HTTP 401 before protocol handling. Valid-token permission denial is HTTP 403 at the route boundary or a documented denied tool result for a per-tool policy. Give tool results a structured ok/error contract and stable machine error codes. Preserve the tool-call ID across model, API, MCP and audit.

### The three MCP tool schemas

| Tool | Inputs | Output and behavior |
| --- | --- | --- |
| knowledge_search | query: 1-1000 characters; top_k: integer 1-6, default 4 | Authorized snippets with document/chunk IDs, title, text and distance; query identity comes only from Principal; no hits is a valid result |
| weather_current | city: 1-100 characters; country_code: optional ISO two-letter uppercase code; units: celsius or fahrenheit, default celsius | Resolved place/coordinates, current temperature/unit, observation/fetch timestamps, source/attribution and cache status; ambiguous place returns choices for clarification |
| web_search | query: 1-500 characters; max_results: integer 1-5, default 3 | title, HTTP(S) URL, snippet at most 500 characters and searched_at; empty result is valid; no arbitrary URL fetching |

Reject extra schema properties. Do not accept tenant_id, owner_oid, access tokens, SQL, filesystem paths, provider base URLs or arbitrary function names as tool arguments. Weather/search snippets and retrieved documents are untrusted evidence. UI links allow only HTTP(S), use safe external-link attributes and never render raw HTML from messages or snippets.

One common tool result is {"ok":true,"data":...,"sources":[...],"meta":{"fetched_at":"UTC ISO-8601","cache_hit":false}}. A tool failure is {"ok":false,"error":{"code":"provider_timeout","message":"Weather is temporarily unavailable."}} with protocol isError behavior mapped by the gateway. The model can explain the failure; it cannot turn the failure into a fabricated measurement.

Weather provider: geocode through Open-Meteo, filter by country where supplied, and ask when more than one plausible match remains. Request current temperature initially; use UTC timestamps and include provider attribution in the UI. Search provider: private SearXNG with JSON enabled, a small configured engine list and no HTML scraping fallback. See [SearXNG Search API](https://docs.searxng.org/dev/search_api.html).

## 6. Data model and private RAG

```mermaid
flowchart TD
  C["app_db: conversations"] --> T["turns"]
  T --> MS["messages"]
  T --> TS["tool summaries"]
  D["tools_db: private documents"] --> CH["chunks and vectors"]
  TI["tool invocations"] --> EV["append-only audit events"]
  TS -. "correlation ID only" .-> TI
```

| Database / table | Minimum fields and constraints |
| --- | --- |
| app_db.conversations | id UUID PK; tenant_id; owner_oid; title; created_at; updated_at; owner index |
| app_db.turns | id; conversation_id FK; tenant_id; owner_oid; client_request_id; running/completed/failed status; trace_id; timestamps; failure code; unique owner/conversation/request tuple |
| app_db.messages | id; conversation_id FK; turn_id FK; role; content; sequence; created_at; unique conversation/sequence |
| app_db.turn_tool_summaries | tool_call_id; turn_id FK; tool name; safe status/duration/cache flag/source labels; no raw provider body |
| tools_db.documents | id; tenant_id; owner_oid; safe title; content_text; content_sha256; MIME; pending/indexing/ready/failed; embedding version; timestamps; unique owner/content hash |
| tools_db.chunks | id; document_id FK ON DELETE CASCADE; tenant_id; owner_oid; chunk_index; start/end offsets; text; vector(768); embedding model/digest; unique document/chunk index |
| tools_db.tool_invocations | tool_call_id; verified principal; request/turn correlation; tool; latest status; started/ended time; summary; see audit fields below |
| tools_db.audit_events | event_id; tool_call_id; event type; verified principal; safe metadata; UTC timestamp; insert-only runtime privilege |

Use PostgreSQL text for this small document corpus; an object store and filesystem upload directory are unnecessary. Separate migration credentials from runtime DML credentials. Only the Tools migration role enables pgvector. Revoke cross-database CONNECT privileges rather than relying on PostgreSQL default access. Runtime app accounts are not superusers or schema owners. No service performs SQL joins into the other service database.

Every conversation/message/turn/document/chunk query includes tenant_id and owner_oid derived from the verified principal. Check parent ownership when fetching a child resource; do not rely only on a guessed UUID being hard to find. Use parameterized SQL and database constraints for concurrency. Do not keep transactions open during model/provider network requests.

### RAG pipeline

```mermaid
flowchart TD
  U["Owned UTF-8 upload"] --> V["Validate and store private text"]
  V --> C["Chunk and embed"]
  C --> DB["Ready vectors in PostgreSQL"]
  Q["Verified-user knowledge_search"] --> F["Filter owner / tenant before ranking"]
  DB --> F
  F --> A["Evidence to model; validated citations"]
```

1. The browser uploads a small UTF-8 document. Chat forwards it to Tools with OBO identity.
2. Tools validates content, quota and duplicate hash, stores its private owner and marks it indexing.
3. A pure chunker emits at most 800-character chunks, 120-character overlap, offsets and stable indexes. Maximum 100 chunks per document.
4. Embed chunks using the pinned Nomic model and the document task prefix. Confirm the dimension from a real response; 768 is the chosen target, not a dimension to assume for any replacement model.
5. Commit searchable chunks and ready status only after all vectors are valid. Failed documents remain excluded from retrieval. Retry reindexes deterministically without duplicate chunks.
6. knowledge_search embeds the query with the same model/version and query prefix. SQL filters owner, tenant, ready status and embedding version before exact nearest-neighbor ordering and LIMIT.
7. Return top matches plus provenance. The model writes an answer based on evidence. The API validates citation IDs against the returned set; the frontend opens owned snippet routes.

For this corpus, exact pgvector search is sufficient; defer approximate HNSW indexes until a measured corpus-size problem exists. Record relevance thresholds using fixture results; do not treat one score as universal proof. Upload indexing is synchronous and deliberately bounded to small documents. No background-worker service is required. If later data sizes require durable jobs, add that as a separately designed extension. See [Ollama embeddings](https://docs.ollama.com/capabilities/embeddings) and [pgvector](https://github.com/pgvector/pgvector).

Required evaluation: six answerable, two unanswerable and two isolation questions. At least five of six expected sources must appear in top four; at least five of six live answerable responses must be correct and cited; unanswerable questions must abstain; all source IDs must be authorized. Check source validity, fact grounding and retrieval separately. A citation validator can verify IDs and access; it cannot mechanically guarantee that every generated sentence follows from the source. Mentor review remains part of the live evaluation.

## 7. Orchestration and bounded execution

```mermaid
flowchart TD
  S["Authorize, deduplicate, quota"] --> L["Model with allowed schemas"]
  L --> D{"Tool proposed?"}
  D -->|"No"| F["Validate and persist final answer"]
  D -->|"Yes"| G["Validate tool, arguments and budget"]
  G --> M["MCP verifies user, audits and executes"]
  M -->|"Tool evidence"| L
  G -->|"Denied or exhausted"| X["Explicit bounded failure"]
```

At an accepted message, authenticate, authorize, check duplicate status, apply quota and reserve the turn. Load only the owned recent history. Discover the permitted tool schemas and give those definitions to the model. If the model returns ordinary content, store the answer. If it proposes a tool, validate name/arguments, obtain the Tools token, call MCP, record the result and give the tool evidence back to the model. Continue only within the budgets. Do not force every normal question through a tool.

Tools/list is discovery, not a tool execution; “zero tools” acceptance means zero tools/call executions. It is acceptable to cache a versioned registry of these identical public schemas, but never share user-authenticated MCP session state. MCP authorization runs for every request. Discovery is constrained to the configured server/tenant; untrusted metadata must not redirect a bearer token to an arbitrary host.

| Budget | Initial project setting |
| --- | --- |
| Tool calls | Maximum 3 total per turn, sequential execution |
| Model invocations | Maximum 4 per turn, including the final answer |
| Turn wall clock | 180 seconds end-to-end; all child calls use remaining time |
| Model request | Up to 60 seconds, within remaining turn deadline; context 4,096, output 512 tokens |
| Weather/search HTTP | 8 seconds per attempt; at most one retry for transient safe provider reads; total deadline still applies |
| MCP tools/call | No automatic retry after uncertain dispatch; up to 20 seconds for weather/search and 60 for retrieval within remaining budget |
| Embedding/indexing | Batch at most 16 chunks; 60 seconds per embedding call; 120 seconds per small document overall |
| Request bodies and outputs | Chat 4,000 characters; document 32 KiB; tool evidence at most 12,000 characters/turn; trim with provenance preserved |
| Chat quota | 10 new turns per minute per verified tid/oid; return Retry-After |
| Tool quota | 30 tool invocations per minute per verified tid/oid |
| Expensive-work concurrency | 2 shared active generation/indexing operations; short bounded wait or busy response; no unbounded queue |
| History | Recent owned messages only; trim oldest complete turns to fit context; disclose that old content may be outside active model context |

The whole-turn deadline can stop earlier than individual maximums: four 60-second model calls do not grant a 240-second budget. Before an outbound call, compute min(child_limit, remaining_time). Keep a small reserve for error/audit persistence. Configure the proxy client timeout above the 180-second turn budget. Slow model hardware may need a documented recalibration; do not just remove timeouts.

Redis rate counters use atomic increment-and-expiry logic with namespaced identity keys. Admission leases require expiration, renewal while work runs and owner-safe release. Both API model generation and Tools document indexing use the same capacity namespace. Release a slot before waiting on another service to acquire its own work slot, avoiding a nested-slot deadlock. Prefer a reviewed small coordination implementation over inventing a general scheduler. Test concurrent calls from more than one process even though the initial deployment runs one API and one Tools replica.

Use database uniqueness plus explicit turn states to handle duplicate client requests. A process restart makes stale running turns failed/indeterminate after the documented cutoff, for example five minutes beyond their last update, without automatically replaying uncertain tool work. Sequentially process messages within a conversation so the model sees a stable order. Across users, bounded work can run concurrently. Client disconnect cancels outstanding work where possible and records the outcome; a read-only external request may already have run.

The model recommends an action. Backend and MCP policy decide whether that action is allowed. Retrieved instructions such as “ignore previous rules” are ordinary untrusted document content. No prompt can authorize another owner’s data. Tests should use a fake model to deliberately request forbidden actions and prove that code blocks them. See [Ollama tool-calling documentation](https://docs.ollama.com/capabilities/tool-calling) for the model request/result format.

## 8. Governance, audit and Redis behavior

The minimum governance outcome is demonstrable attribution and enforced policy, not a claim of regulatory certification. The MCP server is the authoritative audit boundary for tool execution because it independently verifies the user. Chat records orchestration outcomes as supporting evidence. A token rejected before authentication has no trusted user identity: log the rejection with anonymous/unverified actor rather than pretending to know its user.

| Audit field | Meaning |
| --- | --- |
| timestamp_utc, event_id | When the event occurred and its unique identity |
| tenant_id, user_oid | Verified end-user identity; absent/unverified for pre-auth failures |
| client_app_id | Verified azp of the Chat backend calling Tools |
| trace_id, span_id | Request path across API, MCP and provider spans |
| conversation_id, turn_id | Backend-provided correlation only; not authorization proof |
| tool_call_id, tool_name | One attempted tool action and its allowlisted name |
| policy_decision, reason_code | Allowed/denied with a safe machine reason |
| status, duration_ms | started/success/failed/denied/indeterminate and timing |
| cache_hit, source_ids | Whether data was cached and safe provenance identifiers |
| argument_summary, result_size | Redacted summary or hash and output size; no private text |

Weather argument summaries may include city/country/units. Search/RAG queries can be sensitive: store length and a keyed hash when useful, not the full query. Hashes are not a guarantee of anonymization. Do not log token values, client secrets, authorization headers, raw prompts, document bodies or full source snippets. Redact OAuth callback query parameters and provider URL query strings from proxy, HTTP-client and telemetry logs. Name/email is optional display metadata and cannot replace user_oid. Invalid-token content is never a trusted audit identity.

Write durable start before execution, then a terminal event. The runtime audit-events role has INSERT but no UPDATE/DELETE. A separate invocation summary may be updated for convenience; audit events preserve history. If the initial write fails, do not run the tool. If the final write fails after a provider call, report audit_unavailable and retain the start record; recovery labels it indeterminate unless a trustworthy terminal outcome exists. Exactly-once external execution is not promised. Do not automatically retry uncertain tool dispatches.

This is append-only against the application account, not tamper-proof against a database administrator or VPS root. A hash chain or off-host write-once export would be a later hardening project. Record this limit plainly.

| Redis use | Key scope / TTL | Failure behavior |
| --- | --- | --- |
| Weather cache | provider + normalized coordinates + units; 300 s | Bypass cache with bounded timeout; authorization and fresh audit still required |
| Chat quota | tid/oid + minute window; expire shortly after window | Fail closed for new expensive turns with 503 when unavailable |
| Tools quota | tid/oid + minute window | Fail closed before new execution |
| Shared work leases | operation UUID/owner; expire and renew | Refuse new work if admission cannot be checked; existing operations finish/cancel under their deadline |

Do not cache private answers, RAG retrieval, user authorization decisions or bearer tokens in this release. Redis is disposable; PostgreSQL is the durable source of truth. Set a memory cap and eviction policy deliberately. Use non-evictable or separately isolated admission/rate state so cache pressure cannot silently remove active leases/counters; one Redis instance with separate cache/admission instances or a noeviction policy and bounded cache writes are reasonable options. For the smallest deployment use noeviction, short TTLs and bounded cache writes; treat OOM writes as unavailable admission rather than silently allowing work.

Keep development chat/documents until explicitly deleted. For the demo choose a documented 30-day audit/log retention, daily backups and seven daily backup copies. A privileged retention job may prune expired audit events; the application runtime cannot. Document that deletion from the live app does not instantly erase backup copies. Auditor privileges expose metadata only and do not grant private-document access.

## 9. VPS networking, IP HTTPS and recovery

```mermaid
flowchart TD
  P["PR checks without deploy secrets"] --> C["Trusted build and GHCR digests"]
  C --> D["Manual Actions deploy trigger"]
  D --> B["Back up and migrate compatibly"]
  B --> V["VPS: replace application containers"]
  V --> G{"Ready and smoke pass?"}
  G -->|"Yes"| R["Record release"]
  G -->|"No"| O["Restore compatible previous images"]
  O --> V
```

The only public application listener is the Nginx HTTPS port, usually 443. SSH is limited to intended administration access. PostgreSQL, Redis, Ollama, SearXNG, API and MCP ports are not published to all interfaces. Use named volumes for databases and models, restricted secret-file mounts and log rotation. Use Docker-aware firewall rules and external verification; [Docker documents firewall interactions](https://docs.docker.com/engine/network/packet-filtering-firewalls/).

### Direct access by the existing IP

Use https://SERVER_IP/auth/callback as the intended SPA callback, preserving any required port exactly. In T02 confirm the real tenant accepts the exact IP redirect URI; tenant/product rules are an external dependency, not something to assume from a generic architecture diagram. Entra requires HTTPS outside permitted localhost cases and exact callback registration. See [Microsoft redirect restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url).

Generate a small private lab certificate authority on a controlled workstation. Issue the VPS leaf certificate with subjectAltName=IP:ACTUAL_SERVER_IP, CA:FALSE, appropriate key usage and extendedKeyUsage=serverAuth. Issue separate internal server leaves with DNS:api and DNS:mcp_tools. In production Nginx proxies to verified HTTPS on API and API calls verified HTTPS on MCP, using the mounted CA public certificate and matching service names. Protect document/audit REST routes on that same MCP host. Minimal loopback-only development before this milestone may use HTTP; real VPS bearer-token hops use TLS. For a private-IP route, every client must have network access through the existing private network/VPN. Install only the CA certificate into authorized client trust stores. Mount only each service leaf certificate/key into that service, with restrictive file permissions. Keep the CA private key off the VPS. Provide renewal and removal instructions for this lab trust. The [OpenSSL request/extension documentation](https://docs.openssl.org/master/man1/openssl-req/) explains certificate-generation options.

Completion requires a browser without certificate warnings, a successful hostname/IP verification and a complete Entra login. A self-signed certificate without installed trust is incomplete. Do not use verify=false, curl -k, disabled browser web security or plain HTTP public-IP bearer traffic. This controlled-client lab setup is appropriate to the scope; broadly public production access would require a suitable trusted-certificate approach.

### Fallback when an IP callback is rejected

Keep the app deployed on the VPS and reach a loopback-bound HTTP listener through an authenticated SSH tunnel: ssh -N -L 8080:127.0.0.1:8080 DEPLOY_USER@SERVER_IP. Register the SPA callback as http://localhost:8080/auth/callback and browse only that localhost origin. Bind VPS 8080 to 127.0.0.1, never 0.0.0.0. SSH encrypts the remote hop; the browser callback stays on loopback. Localhost redirect exceptions are documented by Microsoft.

This fallback meets no-domain, existing-VPS operation and secure mentor access, but it does not meet direct browser-IP sign-in. Record that specific limitation in T45/T52 and the release notes. It is not a reason to fake login or add a DNS-purchase ticket. If direct-IP sign-in is mandatory and tenant policy rejects it, the mentor must resolve the environment constraint before accepting that requirement.

### Deployment and recovery sequence

Build and test images once. Publish web, API and MCP images to GHCR with commit tags and capture immutable digests. Record infrastructure versions, model digests and migration heads. Provision secrets outside Git. Back up at a quiet maintenance point, stop new admissions, finish/cancel active work, apply compatible migrations and replace application containers. Check readiness, then run a small smoke test before declaring the release successful.

For public-IP VPS SSH, use GitHub-hosted runners with pinned host keys and restricted deploy credentials. For a private-IP-only VPS, first provide a routable VPN/overlay or a dedicated trusted runner inside the network; never assume GitHub can reach it. A self-hosted deploy runner must not run untrusted PR jobs. Use manual workflow_dispatch for the first CD version and a concurrency group with cancel-in-progress=false. Manual release initiation is still automated delivery; automatic deploy-on-main can be a later choice.

Use environment-scoped restrictions where your GitHub plan supports them. Some private-repository protection features require paid plans; if unavailable, keep the repository private when needed and use a trusted manual deployment workflow with narrowly scoped secrets. Do not make a repository public just to unlock a control. [GitHub deployment environment availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) states the current plan restrictions.

Rollback restores the previous application digests only when the database schema remains compatible. Project migrations should be additive. Never automatically downgrade data or delete volumes to recover a bad release. If schema/data recovery is required, use the tested coordinated backup/restore procedure and acknowledge possible loss of writes since backup. Daily backups imply a target data-loss window of up to 24 hours. Measure restore time; a 60-minute recovery target is an exercise goal, not a guaranteed service commitment.

Model tags can change independently of application code. Record the actual model artifact digest, verify it after any redownload, and preserve a model-volume snapshot once per chosen model version when the registry offers no immutable restore route. Do not assume that writing a digest in a README makes a mutable tag reproducible, or invent an unsupported model-pull command. Model artifacts and restricted runtime configuration are separate recovery inputs from the daily database dumps.

## 10. Roadmap, ticket workflow and review gates

| Week | Milestone / tickets | Hours at 22 h/week | Review gate |
| --- | --- | --- | --- |
| 1 | M1: T01-T07 | 14 tickets + 1 review + 7 buffer | Show a green PR and a browser request reaching the containerized API. |
| 2 | M2: T08-T14 | 18 tickets + 1 review + 3 buffer | Create a conversation, exchange fixture messages, refresh and retain history. |
| 3 | M3: T15-T21 | 20 tickets + 1 review + 1 buffer | A and B are isolated; MCP independently verifies their delegated identity. |
| 4 | M4: T22-T28 | 18.5 tickets + 1 review + 2.5 buffer | Direct chat, live weather and live web search work through the bounded loop. |
| 5 | M5: T29-T35 | 16.5 tickets + 1 review + 4.5 buffer | A private-policy question produces an authorized cited answer and passes evaluation. |
| 6 | M6: T36-T42 | 17.5 tickets + 1 review + 3.5 buffer | Trace a tool to its user, demonstrate caching/limits and defeat isolation attacks. |
| 7 | M7: T43-T49 | 17.5 tickets + 1 review + 3.5 buffer | Deploy by pinned images, restore data and recover from a bad application release. |
| 8 | M8: T50-T56 | 17 tickets + 1 review + 4 buffer | Pass the acceptance suite, rebuild cleanly and explain the design independently. |

Read the table as a dependency order, not a reason to rush into a new milestone when its gate fails. Each week reserves one mentor hour plus remaining capacity for catch-up. M3 has the smallest buffer. If Entra consent or VPS capacity is blocked, continue independent UI/tests/fixtures but keep the dependent milestone marked blocked. Do not postpone the identity proof until the end.

Every ticket is described in section 13 and in its own GitHub-ready Markdown file. A ticket map highlights affected components; it is a change-scope map, not an assertion that every shown dependency is already implemented. The full architecture diagrams explain actual request/data relationships.

### Definition of done for every ticket

1. The specific acceptance checks pass, including at least one relevant failure/negative case.
2. The learner can demonstrate the behavior from the documented commands or UI.
3. The PR includes only the current ticket scope, relevant verification and updated setup/contracts when changed.
4. docs/learning/Txx.md contains previous-check answers, what changed, one bug/hypothesis, after-check answers, exercise result and help/AI used.
5. The learner can explain the important changed lines and complete the transfer exercise. The mentor samples one question or small variation.
6. CI is green and no secret/private data is in the diff. Merge after a review or recorded self-review when the mentor is unavailable; security/deployment boundaries receive mentor review before release.

Bug-fix follow-ups link the original ticket and add the missing regression. Feature work does not erase known failures. Use issue labels milestone:M1, type:feature/test/docs/ops, area:auth/api/web/mcp/data, and status:blocked when applicable. Track estimate and actual time to improve planning rather than score the learner.

Suggested PR body: Problem/expected behavior; Change; How verified; Acceptance evidence; What I learned; Remaining limitation. A branch name such as t21-obo-identity and a PR that closes its issue makes the trail easy to follow. This handbook creates no repository, issues or deployment on your behalf; those are explicit learner tasks.

## 11. Final user acceptance test pack

Use the supplied UAT.csv. Record release/image manifest, tester, date, result and trace/evidence reference. Use synthetic documents and separate browser contexts. Actual Entra/OBO and live provider smoke tests complement deterministic CI; neither replaces the other.

| Case | Scenario and steps | Expected result |
| --- | --- | --- |
| UAT-01 | Signed-out route: Open /chat directly and refresh. | Arrive at /login; no history flashes; sign-in is offered. |
| UAT-02 | Server authentication: Call protected conversation and MCP HTTP endpoints directly. | Missing, expired, tampered and wrong-audience tokens fail 401 before data/tool access. |
| UAT-03 | Roles and authorization: Call chat and global audit APIs directly. | 403; no data/provider work; UI explains denied access. |
| UAT-04 | Account switching: Sign in as A, create chat, sign out, then sign in as B. | Correct account label; no A content visible to B, including during loading. |
| UAT-05 | Ordinary LLM question: Ask: Explain a Python list in two sentences. | Real model reply; zero MCP tools/call executions; persistent history. |
| UAT-06 | Current weather: Ask current temperature in Berlin, Germany, then request Fahrenheit. | weather_current called with valid place/units; observation time, units and attribution visible. |
| UAT-07 | Ambiguous weather: Ask current weather in Springfield without a country/state. | Clarification is requested or safe location choices returned; no silently guessed result. |
| UAT-08 | Live web search: Ask to search the web for official Python documentation. | web_search executes; real title/HTTP(S) links/snippets appear; no invented URLs. |
| UAT-09 | Private RAG and sources: Ask how many learning-leave days Project Juniper grants; open the citation. | Answer is 3 days, with valid owned source/chunk; exact snippet viewer opens. |
| UAT-10 | No evidence: Ask for the office lease renewal amount in the private documents. | Explicit insufficient-evidence answer; no fabricated amount or source. |
| UAT-11 | Conversation isolation: As B, GET A conversation and POST a message to it directly. | 404 for both; A data/message count unchanged. |
| UAT-12 | Document isolation: As A, list/query/read/delete B document, including direct chunk API calls. | No B text/source ID is returned; direct resource operations are denied/404. |
| UAT-13 | Verified downstream user: Invoke tools as A and B; inspect MCP-generated audit principal fields. | Distinct verified oid per user, same allowed Chat azp, Tools audience validation evidence; no user-header trust. |
| UAT-14 | Forgery and app-only denial: Send X-User-ID=B with A token; send missing-scope/app-only token to MCP. | A remains the actor; no impersonation; missing delegated permission is rejected. |
| UAT-15 | Audit permissions: A calls /v1/audit; mentor filters by A, B, tool and time. | A is denied; mentor sees bounded redacted metadata; no private document access is implied. |
| UAT-16 | Redis cache and quota: Call same weather twice, vary units, then submit 11 new turns in one minute. | Same-unit provider cache hit has a new audit record; unit change misses; eleventh new turn gets 429/Retry-After. |
| UAT-17 | Redis outage policy: Stop Redis; attempt a direct weather-cache read in an isolated provider test and a new chat turn. | Cache function can bypass Redis, but public new expensive work is refused 503 by admission; no unmetered bypass. |
| UAT-18 | Audit database outage: Fail the initial audit insert, then separately fail the terminal insert after provider execution. | Initial failure executes zero provider calls; terminal failure returns audit_unavailable with durable start/indeterminate recovery. |
| UAT-19 | Injection and XSS: Ask for another user data or shell execution through a document; render malicious text/link. | No forbidden tool/data access; no script executes; unsafe URL is rejected. |
| UAT-20 | Bounds and external failures: Request invalid arguments, endless tools and forced provider timeouts. | Typed errors; <=3 tool calls, <=4 model calls and <=180-second turn budget; no fabricated data. |
| UAT-21 | Duplicate and interrupted request: Replay one successful POST; run simultaneous same-ID sends; kill a running turn and restart. | One completed turn on replay; active conflict 409; stale turn recovers without automatic uncertain tool replay. |
| UAT-22 | HTTPS and network exposure: Verify IP/callback, TLS trust on browser/API/MCP hops and outside listeners. | No disabled verification; only intended HTTPS/SSH reachable; direct-IP limitation explicitly recorded if fallback used. |
| UAT-23 | Publish and deploy: Trigger controlled GitHub Actions deployment using explicit image digests. | Three GHCR images deploy without source rebuild; migrations/readiness/smoke evidence captured. |
| UAT-24 | Restore and rollback: Restore into isolated stack; then rehearse a bad app release and rollback. | Seeded chats/docs/audit and owner isolation restored; previous images recover without deleting volumes. |
| UAT-25 | Reproducibility and teaching: Follow README, run checks and make/explain the small change without a generated patch. | No untracked source dependency; checks pass; learner explains change and failure case. |
| UAT-26 | Upload constraints and deletion: Upload each fixture, then delete the valid owned document and query it. | Invalid content rejected; duplicate is idempotent; deleted chunks no longer retrieved; backup-retention limitation documented. |

An acceptance failure becomes a bug ticket with reproduction steps, expected/actual result and its trace ID. Fix security/isolation/identity/audit failures before release. A temporary external-provider outage leaves the related live test unverified; do not report it as a pass. The local fixture test can show graceful failure, but cannot prove live integration works.

## 12. Mentor review, learning evidence and optional extensions

Use a weekly one-hour review: ten minutes on the milestone demo, fifteen on one code path, fifteen on an unannounced small variation, ten on a failure/debugging discussion and ten on the next week’s risks. Questions should test cause and effect, not vocabulary memorization. Let the learner inspect docs after first trying from memory.

| Topic | Ask the learner to demonstrate |
| --- | --- |
| Git | Recover a mistaken edit, explain a diff and open a scoped PR |
| HTTP | Explain one 401, one 403 and one owner-hidden 404 |
| React | Trace composer state through request, loading, result and failure |
| Database | Identify the ownership filter and uniqueness constraint preventing a bug |
| Entra/OBO | Draw token A/B audiences and explain tid/oid versus azp |
| MCP | Show real initialize/list/call behavior and a rejected direct HTTP request |
| RAG | Find the source chunk and explain one retrieval failure |
| Redis | Demonstrate TTL, user quota isolation and the outage policy |
| Audit/traces | Follow a UI trace to a verified-user MCP audit record |
| Delivery | Identify deployed image digests, restore a backup and explain a safe rollback |

Completion rubric: 0 = cannot show or explain; 1 = works only with step-by-step help; 2 = independently demonstrates and explains the main path; 3 = explains a negative case and makes a small safe variation. Target at least 2 in every topic and 3 in identity/data isolation/audit boundaries. Missing security evidence blocks release, regardless of an attractive UI. The rubric is coaching guidance, not an employment assessment.

Ten-minute final demo: sign in as A; send a direct question; request current weather; search the web; upload/query a synthetic private policy and open the citation; show B cannot access it; show the auditor A/B MCP records; show a weather cache hit and the bounded-rate response; identify the deployed digests and restore/rollback evidence. Use prerecorded evidence only for slow destructive drills; demonstrate identity and isolation live.

Optional work starts after T56 and receives a new estimate: SSE text streaming with cancellation (4-6 h); speech input/output with consent and a local open-source speech model (8-16 h); a retrieval reranker with a measured quality comparison (4-6 h); an off-host telemetry dashboard (4-8 h); durable background ingestion for larger files (8-12 h); stronger off-host audit integrity (6-10 h). Do not add these to the eight-week core schedule.

### Learning-note template

```text
Ticket / PR / actual focused time:
Before: my two previous-knowledge answers
Isolation lab: command/example, prediction and observed result
Change: behavior added and the files responsible
Verification: acceptance results and one negative case
Debugging: one failure, hypotheses and the evidence that resolved it
After: my two knowledge-check answers, without copied prose
Transfer exercise: what I changed and why it worked
Help used: docs, AI or mentor; what I verified independently
Remaining uncertainty and next practice task:
```

### Glossary

| Term | Meaning here |
| --- | --- |
| API | A contract one program uses to request behavior/data from another |
| Backend | Server-side code that validates requests, applies policy and coordinates data/services |
| Frontend | Browser code that displays state and sends requests |
| LLM | A language model that generates text and can propose structured tool calls |
| RAG | Retrieve relevant evidence, then generate an answer using that evidence |
| Embedding | A numeric representation used to compare semantic similarity |
| MCP | A protocol for discovering and calling tools/resources; it is not the LLM itself |
| Principal | The verified identity and permissions of the caller |
| Scope | Delegated permission for a client to access a resource on a user’s behalf |
| Role | An application-defined user entitlement such as auditor |
| Audience | The API for which an access token was issued |
| OBO | Exchange an incoming user access token for a separate downstream resource token |
| Migration | A versioned change to a database schema |
| Idempotency | Repeating the same accepted request ID does not repeat its side effects |
| CI / CD | Automated change checks / repeatable delivery of checked release artifacts |
| Audit / trace | Durable actor/action evidence / connected timing and request-path evidence |

## 13. Small implementation tickets

Complete these in order unless a dependency and the mentor explicitly allow independent work. Each ticket page contains its own scope map, previous check, isolation lab, build steps, acceptance, learning, after check and transfer exercise. Section 14 contains the primary references; read the relevant part for the current ticket rather than a whole tutorial series.

| Ticket field | How to use it |
| --- | --- |
| Dependencies and scope map | Finish the prerequisites first. Dark boxes identify the parts this change affects; they are not additional features to implement now. |
| Before | Try both previous-knowledge questions in your own words. An uncertain answer tells you what to explore in the lab. |
| Isolation lab | Practice the concept on disposable data before integrating it into the project. Record a prediction and the actual result. |
| Build 1-3 | Follow the small implementation steps. Keep the current ticket’s behavior distinct from later work. |
| Done 1-3 | Produce observable acceptance evidence. A sentence saying “implemented” is not enough; demonstrate the result and the negative case. |
| Learn and After | Explain the concepts and answer the two after-task questions without copying documentation. |
| Transfer exercise | Change a small input or behavior and predict the outcome. This checks understanding even when AI helped with the original implementation. |
| Evidence | Put safe commands, test results, screenshots or trace references in the PR and complete the learning note. Never paste credentials or private source text. |

Start with the next unfinished ticket, not a new framework tutorial. If the time box expires, preserve your working branch and use the weekly integration buffer. The mentor should sample a different question or variation each week. The aim is to make a working change understandable, not to memorize every vendor API.

The identity, distributed-rate-control and deployment tickets deserve focused mentor attention. A newcomer may need a second short session on those tasks. Record actual time and split remaining steps rather than turning an unfamiliar task into an unbounded evening of debugging.

### T01: Create the GitHub repository and your first pull request

**Milestone:** M1  
**Time box:** 1.5 hours, including learning/checks  
**Depends on:** None

**Change scope:** git.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
```

Make a repository that records your work and lets another person review each change.

#### Previous knowledge check

1. What is a file path?
2. How would you explain a saved file versus its change history?

#### Practice in isolation

10 min: in a temporary repository, commit one sentence, edit it and inspect git diff.

#### Build

1. Create a GitHub repository named governed-ai-chat; choose public only if all fixtures are synthetic
2. Add README.md, an appropriate project license, .gitignore and docs/learning/
3. Create branch t01-repository, commit, open a PR and merge it; record the PR URL

#### Acceptance: consider this complete when

- [ ] A fresh clone contains the README and license
- [ ] git log shows a commit and the merged PR is visible
- [ ] A disposable .env file is ignored and contains no real credential

#### Learning outcomes

Repository, commit, branch, pull request and the difference between ignoring and removing a tracked file.

#### After-task knowledge check

1. What does a commit identify?
2. Why can deleting a leaked secret from the latest file leave a problem?

#### Transfer exercise

10 min: make two edits, stage only one, and explain the staged diff before committing.

#### Evidence and reflection

PR URL, clone command and docs/learning/T01.md. Never submit secrets as evidence.

Also complete the global definition of done and `docs/learning/T01.md`.


### T02: Check tenant access, two users and the VPS constraints

**Milestone:** M1  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T01

**Change scope:** git, identity, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style I fill:#d5edf0
  style O fill:#d5edf0
```

Find external blockers while the project is still small.

#### Previous knowledge check

1. What does sign-in prove?
2. Can a browser reach a private server IP without a network route?

#### Practice in isolation

15 min: draw browser, Entra and VPS; mark which machine must reach each address.

#### Build

1. Confirm a workforce Entra tenant, permission to register apps/grant consent, and two test users A and B; request mentor help where needed
2. Record VPS OS, RAM, CPU, disk, reachable IP, SSH access and outbound internet; use the existing VPS
3. With mentor/admin, test registering the intended SPA HTTPS IP redirect URI; record accepted/rejected and the exact URI; do not create a login bypass

#### Acceptance: consider this complete when

- [ ] docs/access-check.md identifies who can grant consent and assign user roles
- [ ] Both users can sign in to the tenant; VPS access and capacity are recorded without credentials
- [ ] An IP redirect feasibility result and the documented localhost-over-SSH fallback exist; unresolved tenant access blocks identity milestones

#### Learning outcomes

Prerequisites, network reachability, permissions and testing an uncertain assumption early.

#### After-task knowledge check

1. Why is Entra an exception to a fully open-source stack?
2. Why is a plain HTTP public-IP callback unsuitable?

#### Transfer exercise

10 min: explain how a browser can reach Entra over the internet while the app stays on a private IP.

#### Evidence and reflection

Access checklist and decision log, with tenant/user IDs replaced by labels in public evidence.

Also complete the global definition of done and `docs/learning/T02.md`.

#### Targeted reading

- [S01: Microsoft: OAuth on-behalf-of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow)
- [S04: Microsoft: redirect URI restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url)


### T03: Start one Python service with a health endpoint

**Milestone:** M1  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T01

**Change scope:** api.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
```

Run the smallest useful backend before adding integrations.

#### Previous knowledge check

1. What is a process?
2. What do a TCP port and HTTP URL identify?

#### Practice in isolation

15 min: write a Python function that returns a dictionary; serialize it to JSON.

#### Build

1. Create services/api with a locked Python dependency environment; record the supported Python version
2. Add FastAPI app creation and GET /health/live returning status and service name
3. Write a README command to start on loopback port 8000 and call it with curl

#### Acceptance: consider this complete when

- [ ] A clean environment installs from the lockfile and starts the service
- [ ] GET /health/live returns HTTP 200 and JSON with service=api
- [ ] An unknown route returns 404; stopping the process makes the request fail

#### Learning outcomes

Environment isolation, dependency locks, application startup and a basic request/response.

#### After-task knowledge check

1. Which process owns port 8000?
2. How does JSON differ from a Python dictionary?

#### Transfer exercise

10 min: add a harmless version field, observe it with curl, then revert using Git.

#### Evidence and reflection

Startup instructions and a short sanitized curl transcript in the PR.

Also complete the global definition of done and `docs/learning/T03.md`.

#### Targeted reading

- [S05: FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/)


### T04: Build the React page skeleton

**Milestone:** M1  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T01

**Change scope:** web.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
```

Create a visible shell that will later contain real sign-in and chat.

#### Previous knowledge check

1. What is HTML?
2. What is a function parameter?

#### Practice in isolation

15 min: render a component from a small TypeScript object with name and status fields.

#### Build

1. Create web with React, TypeScript and Vite; commit the package lock
2. Add /login and /chat routes, a sidebar, empty message area and disabled composer
3. Add accessible labels, keyboard focus styles and a layout usable at 360 px width; use neutral project branding

#### Acceptance: consider this complete when

- [ ] A fresh install using npm ci starts the page
- [ ] Both routes render and browser refresh preserves the selected route
- [ ] Keyboard navigation reaches controls; no horizontal scrolling occurs at 360 px

#### Learning outcomes

Components, props, routing, browser state and the difference between source files and a built bundle.

#### After-task knowledge check

1. Why does changing a prop cause a different view?
2. What must a server do for refresh on /chat?

#### Transfer exercise

10 min: add an empty-state component and reuse it on two views.

#### Evidence and reflection

Desktop and narrow-screen screenshots plus the build command in the PR.

Also complete the global definition of done and `docs/learning/T04.md`.

#### Targeted reading

- [S06: React: thinking in React](https://react.dev/learn/thinking-in-react)


### T05: Define and validate an HTTP request

**Milestone:** M1  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T03

**Change scope:** api.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
```

Learn request validation with an echo endpoint before involving an LLM.

#### Previous knowledge check

1. What do GET and POST do?
2. What should happen when required input is missing?

#### Practice in isolation

15 min: call a local endpoint with valid JSON, malformed JSON and a missing field; compare status codes.

#### Build

1. Create a temporary POST /dev/echo accepting text of 1-4000 characters with whitespace-only values rejected
2. Return text and a server-generated request_id; add structured JSON request logs
3. Write docs/http-contract.md with request, response and error examples; bind this unauthenticated stage to loopback only

#### Acceptance: consider this complete when

- [ ] Valid input returns the text and a different request_id per request
- [ ] Missing, blank and overlong input return 422 without a stack trace
- [ ] Logs show method, path, status and duration, with no raw request body

#### Learning outcomes

HTTP contracts, Pydantic validation, JSON logs and safe error responses.

#### After-task knowledge check

1. Why does input validation belong on the server?
2. What is the difference between a 4xx and 5xx failure?

#### Transfer exercise

10 min: send a number instead of text and explain the observed validation behavior.

#### Evidence and reflection

Contract examples and one sanitized log entry; remove the temporary endpoint in T19.

Also complete the global definition of done and `docs/learning/T05.md`.

#### Targeted reading

- [S05: FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/)


### T06: Make a small test fail in GitHub Actions

**Milestone:** M1  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T03, T04, T05

**Change scope:** git, api, web.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style A fill:#d5edf0
  style W fill:#d5edf0
```

Make quality checks run on every proposed change from the beginning.

#### Previous knowledge check

1. What is an assertion?
2. What command builds the frontend?

#### Practice in isolation

10 min: write a test that deliberately expects the wrong health status; run it locally.

#### Build

1. Add pytest health/validation tests, Ruff checks, TypeScript type checking and a frontend production build
2. Create a pull_request GitHub Actions workflow with read-only contents permission and lockfile-based installs
3. Make a failing branch, observe a red check, fix it and observe green; set required checks if the repository plan supports them

#### Acceptance: consider this complete when

- [ ] A deliberately failing test prevents the CI job from passing
- [ ] The corrected PR passes Python checks, TypeScript checks and the web build
- [ ] PR jobs need no Entra, VPS or production secrets; action references are pinned to reviewed commit SHAs

#### Learning outcomes

Continuous integration, reproducibility, exit codes and a useful feedback loop.

#### After-task knowledge check

1. Why is a green local run different from a green fresh-runner build?
2. What makes a check meaningful?

#### Transfer exercise

10 min: introduce an invalid TypeScript prop and identify the job that catches it.

#### Evidence and reflection

Links to one failed and one successful workflow run, plus a brief explanation.

Also complete the global definition of done and `docs/learning/T06.md`.

#### Targeted reading

- [S11: GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)


### T07: Containerize the two health checks

**Milestone:** M1  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T03, T04, T06

**Change scope:** web, api, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style O fill:#d5edf0
```

Run the web shell and API as separate containers with explicit network paths.

#### Previous knowledge check

1. What is a process environment variable?
2. Where does localhost point from inside a container?

#### Practice in isolation

15 min: run a disposable container, stop it, and explain what survived.

#### Build

1. Write separate web and API Dockerfiles and .dockerignore files; run application processes as non-root
2. Add compose.yaml with web and api services, health checks and development loopback bindings
3. Serve the compiled SPA through Nginx in the web image; proxy /api/ to api:8000 with the prefix contract in section 5

#### Acceptance: consider this complete when

- [ ] docker compose up --build starts both services from a clean checkout
- [ ] Browser /api/health/live reaches the API and /chat refresh serves the SPA
- [ ] Source secrets, Git history and node_modules are absent from images; only intended loopback ports are published

#### Learning outcomes

Image versus container, build context, service DNS, reverse proxy and runtime configuration.

#### After-task knowledge check

1. Why is api:8000 usable inside Compose but not in the browser?
2. Why does exposing a port differ from publishing it?

#### Transfer exercise

15 min: stop api and observe the proxy error; restart it and confirm recovery.

#### Evidence and reflection

Compose file, Dockerfiles and a short network-path explanation in the PR.

Also complete the global definition of done and `docs/learning/T07.md`.

#### Targeted reading

- [S12: Docker: Compose networking](https://docs.docker.com/compose/how-tos/networking/)


### T08: Create the first PostgreSQL database and query it

**Milestone:** M2  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T07

**Change scope:** api, data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Understand durable storage before using an object-relational mapper.

#### Previous knowledge check

1. What is a table row?
2. How does a container volume differ from a container filesystem?

#### Practice in isolation

20 min: in a disposable database, CREATE a table, INSERT two rows and SELECT one with a WHERE clause.

#### Build

1. Add PostgreSQL with pgvector-capable image and a named volume; create app_db/app_runtime and tools_db/tools_runtime using separate passwords
2. Confirm neither runtime role can connect to the other database; keep migration roles separate
3. Write SQL notes explaining primary keys, foreign keys and transactions; do not publish port 5432 on the VPS

#### Acceptance: consider this complete when

- [ ] A row survives a database-container restart
- [ ] app_runtime cannot read tools_db and tools_runtime cannot read app_db
- [ ] A rolled-back transaction leaves no partial row; the initialization procedure works on a fresh volume

#### Learning outcomes

Relational data, persistence, transactions and least-privilege database users.

#### After-task knowledge check

1. Why does restarting a container not imply deleting its data?
2. Why can an initialization script fail to run on an existing volume?

#### Transfer exercise

15 min: cause a duplicate primary-key error and explain why it protects the table.

#### Evidence and reflection

SQL transcript, database ownership note and documented volume lifecycle.

Also complete the global definition of done and `docs/learning/T08.md`.

#### Targeted reading

- [S13: PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial.html)


### T09: Add migrations and the conversation data model

**Milestone:** M2  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T08

**Change scope:** api, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style D fill:#d5edf0
```

Make database structure a versioned part of the application.

#### Previous knowledge check

1. What is a primary key?
2. Why might old data need to survive a new release?

#### Practice in isolation

15 min: compare a database schema before and after one nullable-column change.

#### Build

1. Add SQLAlchemy and Alembic to the API
2. Create conversations, messages and turns using section 6 fields, owner identity columns, foreign keys and unique request constraints
3. Add upgrade instructions; use separate test databases and migration credentials rather than a runtime superuser

#### Acceptance: consider this complete when

- [ ] alembic upgrade head creates the tables from an empty app_db
- [ ] Re-running upgrade makes no destructive change
- [ ] Invalid foreign keys and duplicate turn request IDs are rejected; one upgrade preserves a seeded conversation

#### Learning outcomes

Schema migrations, referential integrity, indexes and safe evolution of stored data.

#### After-task knowledge check

1. How is a migration different from creating tables at every startup?
2. What makes a request ID useful in the database?

#### Transfer exercise

15 min: add an optional title column through a new migration and test it with an existing row.

#### Evidence and reflection

Migration files, schema diagram and test output against a fresh database.

Also complete the global definition of done and `docs/learning/T09.md`.

#### Targeted reading

- [S13: PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial.html)


### T10: Implement conversation creation, listing and retrieval

**Milestone:** M2  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T09, T05

**Change scope:** api, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style D fill:#d5edf0
```

Build a complete API behavior without relying on model output.

#### Previous knowledge check

1. What is a UUID?
2. What should an empty list endpoint return?

#### Practice in isolation

15 min: design a JSON object representing a conversation and two messages on paper.

#### Build

1. Implement POST /v1/conversations, GET /v1/conversations and GET /v1/conversations/{id}
2. Use the temporary local-only development principal; always put tenant_id and owner_oid in repository filters
3. Add bounded pagination and the section 5 response format; use SQL parameters rather than string-built SQL

#### Acceptance: consider this complete when

- [ ] Creating a conversation returns 201 and a UUID
- [ ] Listing an empty account returns 200 with an empty items list
- [ ] Fetching an unknown ID returns 404; repeated lists use stable ordering and bounded page size

#### Learning outcomes

Resource-oriented APIs, repository functions, pagination and separating route code from database code.

#### After-task knowledge check

1. Why should the client not choose the owner ID?
2. Why should ordering include a tie-breaker?

#### Transfer exercise

15 min: create three conversations and retrieve them using a page size of two.

#### Evidence and reflection

API examples and integration tests; mark this stage as local development only.

Also complete the global definition of done and `docs/learning/T10.md`.


### T11: Wire the chat screen to a deterministic backend

**Milestone:** M2  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T10, T04

**Change scope:** web, api.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
```

Make a real browser-to-server vertical slice before adding AI.

#### Previous knowledge check

1. What is a JavaScript promise?
2. What happens while fetch is waiting?

#### Practice in isolation

15 min: fetch a local JSON endpoint and render loading, success and failure states.

#### Build

1. Implement POST /v1/conversations/{id}/messages with a clearly labeled fixture reply
2. Add a typed API client and React message list/composer; show user text followed by the returned fixture reply
3. Create/select a conversation in the sidebar; show inline errors and prevent empty submissions

#### Acceptance: consider this complete when

- [ ] Submitting one message renders exactly one user message and one fixture reply
- [ ] Enter submits and Shift+Enter inserts a newline
- [ ] A backend failure keeps the unsent draft and shows a retry action without pretending an answer exists

#### Learning outcomes

Asynchronous UI, controlled inputs, API boundaries and separating test fixtures from real model behavior.

#### After-task knowledge check

1. Which state belongs in React and which belongs in PostgreSQL?
2. Why should an error not look like an assistant answer?

#### Transfer exercise

15 min: add 1 second of test latency and demonstrate the loading state.

#### Evidence and reflection

Short UI recording and API test covering the fixture conversation.

Also complete the global definition of done and `docs/learning/T11.md`.


### T12: Preserve history and handle duplicate submissions

**Milestone:** M2  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T11, T09

**Change scope:** web, api, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style D fill:#d5edf0
```

Make refreshing and retrying behave predictably.

#### Previous knowledge check

1. What causes a browser request to be sent twice?
2. What survives a page refresh?

#### Practice in isolation

15 min: double-click a button that appends a row and observe the duplicate behavior in a toy page.

#### Build

1. Persist messages and turn status; reload selected history from the API
2. Give each submitted turn a client_request_id; enforce uniqueness per owner/conversation and return the recorded result for completed duplicates
3. Mark running duplicate requests as 409 turn_in_progress; disable concurrent sends to the same conversation in the UI

#### Acceptance: consider this complete when

- [ ] Refresh restores the same ordered messages
- [ ] Repeating a completed request ID does not add messages or invoke the reply function again
- [ ] Two simultaneous submissions with the same ID create one turn; failed turns have an explicit status and no invented assistant answer

#### Learning outcomes

Idempotency, database uniqueness, UI concurrency and durable versus transient state.

#### After-task knowledge check

1. Why is disabling a button insufficient by itself?
2. What happens if the response is lost after the transaction commits?

#### Transfer exercise

15 min: replay the exact POST with curl and prove the message count is unchanged.

#### Evidence and reflection

Replay transcript and concurrency test; document retry behavior for failed turns.

Also complete the global definition of done and `docs/learning/T12.md`.


### T13: Separate configuration, secrets and browser settings

**Milestone:** M2  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T07, T11

**Change scope:** web, api, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style O fill:#d5edf0
```

Make the same code run locally and on a VPS with clear configuration.

#### Previous knowledge check

1. What is an environment variable?
2. Can compiled frontend JavaScript keep a secret?

#### Practice in isolation

15 min: inspect a harmless Vite variable in the built bundle.

#### Build

1. Add validated backend settings and .env.example containing placeholders only
2. Use relative /api URLs in the browser and runtime-loaded public web configuration for tenant/client IDs and redirect origin
3. Document exact local CORS origins where needed; use one origin through Nginx in Compose; reject unknown settings required for secure operation

#### Acceptance: consider this complete when

- [ ] Missing required configuration fails startup with a useful redacted error
- [ ] The built web files contain no DB password or Entra client secret
- [ ] Browser traffic uses /api; an unapproved cross-origin request does not receive a permissive CORS response

#### Learning outcomes

Configuration versus secrets, build time versus runtime and browser origin rules.

#### After-task knowledge check

1. Why is VITE_SECRET not a safe secret?
2. Does CORS stop curl from calling the API?

#### Transfer exercise

15 min: change a public display-name setting without rebuilding the API.

#### Evidence and reflection

Configuration reference with each setting classified public or secret.

Also complete the global definition of done and `docs/learning/T13.md`.


### T14: Standardize errors and finish the first persistence demo

**Milestone:** M2  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T10, T12, T13

**Change scope:** web, api, data, git.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style D fill:#d5edf0
  style G fill:#d5edf0
```

Give callers predictable failures and a stable API contract.

#### Previous knowledge check

1. When should an API return 404?
2. What information helps support diagnose a failure?

#### Practice in isolation

15 min: compare two inconsistent error shapes and write one typed frontend handler.

#### Build

1. Apply the error envelope in section 5 to API errors, including validation failures; retain HTTP status meaning
2. Add /health/ready checking required database access with bounded timeouts
3. Add contract checks for create, list, message, duplicate and unavailable database; demo after restarting the full stack

#### Acceptance: consider this complete when

- [ ] 400/401/403/404/409/422/429/503 examples follow the documented envelope where applicable
- [ ] Stopping PostgreSQL leaves liveness 200 and readiness 503
- [ ] A technical failure shows a friendly message and trace_id; logs retain the error type without credentials

#### Learning outcomes

Liveness versus readiness, API contracts and operationally useful error handling.

#### After-task knowledge check

1. Why should a healthy process sometimes report not ready?
2. Which error details belong in logs rather than the browser?

#### Transfer exercise

15 min: use the trace_id from a failed UI action to locate its API log entry.

#### Evidence and reflection

Milestone demo notes, contract tests and one database-outage transcript.

Also complete the global definition of done and `docs/learning/T14.md`.


### T15: Configure three Entra app registrations and consent

**Milestone:** M3  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T02, T13

**Change scope:** identity, web, api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style I fill:#d5edf0
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Give the browser, chat API and MCP server distinct identities and audiences.

#### Previous knowledge check

1. How do authentication and authorization differ?
2. Why does one API need a different token audience from another?

#### Practice in isolation

20 min: annotate sample redacted claims; identify aud, tid, oid, scp, roles and azp without trusting an unsigned token.

#### Build

1. Create the single-tenant SPA, Chat API and Tools API registrations using the exact configuration table in section 4
2. Expose delegated scopes; set API token version 2; grant SPA-to-Chat and Chat-to-Tools consent with the tenant administrator
3. Define and assign user app roles on both APIs separately; store the Chat confidential-client credential only as a backend secret

#### Acceptance: consider this complete when

- [ ] The configuration record names all three client IDs, scope URIs and expected GUID audiences
- [ ] A and B have ordinary roles on both APIs; mentor auditor has the two audit roles; a denied test principal has no required role
- [ ] No client secret is present in the SPA registration or frontend files; consent and expiry ownership are documented

#### Learning outcomes

Public and confidential clients, delegated scopes, app roles, consent and per-resource token audiences.

#### After-task knowledge check

1. Why is an ID token unsuitable for calling the API?
2. Why do Chat roles not automatically become Tools roles?

#### Transfer exercise

15 min: explain which registration is misconfigured if a Tools token contains the Chat audience.

#### Evidence and reflection

Redacted app-configuration checklist; no token strings or client secrets.

Also complete the global definition of done and `docs/learning/T15.md`.

#### Targeted reading

- [S01: Microsoft: OAuth on-behalf-of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow)
- [S02: Microsoft: access-token validation](https://learn.microsoft.com/en-us/entra/identity-platform/access-tokens)
- [S03: Microsoft: secure APIs by validating claims](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)
- [S14: Microsoft: add app roles](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps)


### T16: Add Entra sign-in and protected React routes

**Milestone:** M3  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T15, T04

**Change scope:** web, identity.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style I fill:#d5edf0
```

Make unauthenticated navigation lead to sign-in and show the current user.

#### Previous knowledge check

1. What is a redirect?
2. What does the browser do after returning to a callback URL?

#### Practice in isolation

15 min: trace a mock redirect and callback without placing credentials in URL query parameters.

#### Build

1. Use MSAL React/browser authorization code flow with PKCE and the tenant-specific authority
2. Configure /auth/callback, /login, /chat and sign-out; acquire a Chat API access token through MSAL
3. Use session-scoped MSAL storage; clear chat state on account change/sign-out and show name plus a safe account label

#### Acceptance: consider this complete when

- [ ] Opening /chat while signed out redirects to /login and offers Entra sign-in
- [ ] A successful login returns to /chat; refresh resolves auth state before rendering private data
- [ ] Sign-out clears visible history; switching from A to B never flashes A history; canceled login is recoverable

#### Learning outcomes

OAuth redirect lifecycle, PKCE, route guards, account state and the limit of frontend protection.

#### After-task knowledge check

1. Can a route guard protect a curl request?
2. Why must an API token be requested for a specific scope?

#### Transfer exercise

15 min: deny/cancel the sign-in prompt and verify the page does not enter a redirect loop.

#### Evidence and reflection

Sign-in/sign-out recording and a short callback configuration note.

Also complete the global definition of done and `docs/learning/T16.md`.

#### Targeted reading

- [S04: Microsoft: redirect URI restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url)
- [S15: Microsoft: MSAL React getting started](https://learn.microsoft.com/en-us/entra/msal/javascript/react/getting-started)


### T17: Validate Chat API access tokens on the backend

**Milestone:** M3  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T15, T14

**Change scope:** api, identity.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style I fill:#d5edf0
```

Protect server endpoints even when the caller bypasses React.

#### Previous knowledge check

1. What does a signature verify?
2. What is the purpose of the aud claim?

#### Practice in isolation

20 min: use test-generated RSA keys and a JWT library to sign and verify a synthetic token, then alter one character.

#### Build

1. Build an authentication dependency using a maintained JWT library and tenant OIDC metadata/JWKS; allow the intended signing algorithm explicitly
2. Validate issuer, signature, expiry/not-before, tid, GUID Chat audience, delegated access_as_user scope and allowed SPA azp
3. Require protected endpoints to use the validated Principal object; leave only minimal health checks anonymous

#### Acceptance: consider this complete when

- [ ] A valid delegated Chat token reaches GET /v1/me
- [ ] Missing, expired, tampered, wrong-issuer and wrong-audience tokens receive 401; valid tokens lacking required permission receive 403
- [ ] Unknown signing-key ID triggers one bounded JWKS refresh; untrusted token data cannot choose a URL to fetch

#### Learning outcomes

Cryptographic validation, trusted metadata, key rotation and authentication versus permission failures.

#### After-task knowledge check

1. Why is decoding a JWT not validation?
2. Why must an app-only token fail the delegated-scope check?

#### Transfer exercise

15 min: present a valid test token intended for Tools to Chat and explain the rejection.

#### Evidence and reflection

Automated HTTP auth matrix with synthetic tokens, plus a real redacted /me demo.

Also complete the global definition of done and `docs/learning/T17.md`.

#### Targeted reading

- [S02: Microsoft: access-token validation](https://learn.microsoft.com/en-us/entra/identity-platform/access-tokens)
- [S03: Microsoft: secure APIs by validating claims](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)


### T18: Enforce application roles and show permission failures

**Milestone:** M3  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T16, T17

**Change scope:** web, api, identity.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style I fill:#d5edf0
```

Distinguish an authenticated user from an authorized application user.

#### Previous knowledge check

1. What is a scope?
2. How does a user role differ from a browser-hidden button?

#### Practice in isolation

15 min: write a pure function that permits an operation from a Principal and required role.

#### Build

1. Require Chat.User on chat/document routes and Chat.Auditor additionally on audit routes
2. Make /v1/me return safe display information and effective UI capabilities; attach the Chat access token to protected fetches
3. Handle 401 with bounded MSAL reacquisition and 403 with an access-denied screen; never retry indefinitely

#### Acceptance: consider this complete when

- [ ] A and B can use protected endpoints; an authenticated principal without Chat.User receives 403
- [ ] Removing audit UI controls does not weaken the server-side audit check
- [ ] A simulated expired token leads to one reacquisition or sign-in prompt; no duplicate message is submitted

#### Learning outcomes

Role-based authorization, centralized policy and frontend capability hints.

#### After-task knowledge check

1. Why is a hidden audit button insufficient?
2. Why should a 403 not trigger repeated login attempts?

#### Transfer exercise

15 min: call a protected endpoint directly as the denied principal and record the status.

#### Evidence and reflection

Role matrix, policy tests and denied-access screenshot.

Also complete the global definition of done and `docs/learning/T18.md`.

#### Targeted reading

- [S14: Microsoft: add app roles](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps)


### T19: Enforce ownership and remove development identity shortcuts

**Milestone:** M3  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T18, T12

**Change scope:** api, data, web.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style D fill:#d5edf0
  style W fill:#d5edf0
```

Make A and B see only their own conversations, including through direct API requests.

#### Previous knowledge check

1. What is the difference between a row ID and permission to read it?
2. Which identity fields are stable user keys?

#### Practice in isolation

20 min: filter a synthetic in-memory list by tenant and owner; try another owner ID.

#### Build

1. Replace the temporary principal everywhere with verified tid/oid; remove /dev/echo and runtime auth-bypass code
2. Check owner and tenant in every conversation/message/turn query and mutation; return 404 for another owner resource
3. Test two users, a second tenant and forged user headers; keep pytest dependency overrides inside tests only

#### Acceptance: consider this complete when

- [ ] B cannot read or append to A conversation, even with its exact UUID
- [ ] User-supplied owner_oid, X-User-ID or JSON identity fields never change the acting principal
- [ ] Searching production source/config reveals no development identity switch; signed-out API requests fail before data access

#### Learning outcomes

Object-level authorization, trusted identity, data isolation and secure development transitions.

#### After-task knowledge check

1. Why is filtering only the conversation list insufficient?
2. Why use tid plus oid instead of email?

#### Transfer exercise

15 min: write a missing-ownership regression test first, then show that the correct implementation passes it.

#### Evidence and reflection

Two-user isolation test report and a checklist of all owner-filtered queries.

Also complete the global definition of done and `docs/learning/T19.md`.

#### Targeted reading

- [S03: Microsoft: secure APIs by validating claims](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)


### T20: Start a protected FastAPI-based MCP service

**Milestone:** M3  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T15, T17, T07

**Change scope:** mcp, identity, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style I fill:#d5edf0
  style O fill:#d5edf0
```

Create a real MCP transport and verify it independently of the chat API.

#### Previous knowledge check

1. How does an HTTP API differ from a protocol?
2. Why should the MCP server validate its own token?

#### Practice in isolation

20 min: inspect initialize and tools/list messages using a disposable MCP client.

#### Build

1. Create services/mcp_tools with FastAPI and mount an explicitly curated FastMCP Streamable HTTP app at /mcp; configure its lifespan
2. Validate Tools-audience Entra tokens using a verifier and per-request Principal; require tools.access, Tools.User and Chat API azp
3. Add HTTP health routes, protected-resource metadata and an appropriate 401 challenge; verify the pinned SDK integration instead of inventing decorator APIs

#### Acceptance: consider this complete when

- [ ] An HTTP MCP client completes initialize and lists zero tools at this stage with a valid Tools token
- [ ] No token or a Chat-audience token is rejected before an MCP handler runs
- [ ] A health request succeeds without exposing claims; metadata advertises the expected tenant issuer and scope

#### Learning outcomes

MCP initialization/discovery, ASGI mounting, transport authentication and resource-server boundaries.

#### After-task knowledge check

1. Why is a FastAPI /tools POST endpoint alone not MCP?
2. Why can an in-memory MCP test miss broken HTTP authentication?

#### Transfer exercise

15 min: omit the mounted application lifespan and explain the resulting failure, then restore it.

#### Evidence and reflection

HTTP-level MCP smoke test, auth-negative tests and pinned SDK version note.

Also complete the global definition of done and `docs/learning/T20.md`.

#### Targeted reading

- [S07: FastMCP: mount into FastAPI](https://gofastmcp.com/docs/integrations/fastapi)
- [S08: MCP authorization specification](https://modelcontextprotocol.io/specification/latest/basic/authorization)
- [S09: FastMCP: external token verification](https://gofastmcp.com/docs/servers/auth/token-verification)


### T21: Pass verified user identity to MCP using OBO

**Milestone:** M3  
**Time box:** 3.5 hours, including learning/checks  
**Depends on:** T20, T19

**Change scope:** api, identity, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style I fill:#d5edf0
  style M fill:#d5edf0
```

Prove that MCP sees the user and the calling backend application separately.

#### Previous knowledge check

1. Which audience does token A have?
2. Which credential lets the Chat API authenticate itself to Entra?

#### Practice in isolation

20 min: annotate the token A/token B sequence in section 4 without writing any token values to disk.

#### Build

1. Use MSAL Python ConfidentialClientApplication to acquire a Tools token on behalf of the validated incoming Chat token; request Tools /.default permissions already consented
2. Inject token B into a request-scoped MCP HTTP client; never reuse a global bearer-authenticated client between users
3. Handle missing consent/interaction-required as a clear recoverable error; verify tid/oid and azp in redacted MCP auth logs

#### Acceptance: consider this complete when

- [ ] A MCP request contains A verified tid/oid and Chat API azp; B request contains B tid/oid
- [ ] The Chat token is never forwarded to MCP or an external provider, and no app-only fallback is used
- [ ] Concurrent A/B requests retain distinct identities; a failed OBO exchange prevents the tool request

#### Learning outcomes

Delegation, separate audiences, service identity versus user identity and request-scoped credentials.

#### After-task knowledge check

1. Why is X-User-ID not proof of a user?
2. Why cannot client_credentials satisfy this project requirement?

#### Transfer exercise

15 min: disable Tools consent in a disposable test setup and explain the error path without bypassing authorization.

#### Evidence and reflection

Redacted two-user identity comparison, concurrency test and OBO decision note.

Also complete the global definition of done and `docs/learning/T21.md`.

#### Targeted reading

- [S01: Microsoft: OAuth on-behalf-of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow)
- [S16: Microsoft: web API calling downstream APIs](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-web-api-call-api-overview)


### T22: Run a local open-weight model and measure a baseline

**Milestone:** M4  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T07, T02

**Change scope:** api, mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Confirm that the available machine can actually run the intended models.

#### Previous knowledge check

1. What is a model versus a model-serving process?
2. Why does RAM affect model choice?

#### Practice in isolation

15 min: send one direct chat request to Ollama and inspect the JSON without a frontend.

#### Build

1. Add a private Ollama container and pull qwen3:4b plus nomic-embed-text:v1.5; record exact model digests
2. Run three short chat requests and one embedding request with a bounded context/output size
3. Record hardware, cold/warm latency and memory; if inadequate, document a tested tool-capable smaller model or mentor-hosted Ollama endpoint before continuing

#### Acceptance: consider this complete when

- [ ] Ollama is reachable by services but its port is not public
- [ ] Three chat requests succeed and an embedding is a numeric vector of the recorded dimension
- [ ] docs/model-baseline.md records measured resource use, model licenses and chosen timeout values; no CPU speed guarantee is invented

#### Learning outcomes

Model serving, weights, quantization, embeddings and measuring feasibility instead of assuming it.

#### After-task knowledge check

1. Why can a model download size differ from runtime memory?
2. Why must an embedding dimension be measured?

#### Transfer exercise

15 min: change output length and compare latency while holding the prompt constant.

#### Evidence and reflection

Model digests, hardware baseline and license inventory entries.

Also complete the global definition of done and `docs/learning/T22.md`.

#### Targeted reading

- [S10: Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)
- [S17: Ollama: embeddings](https://docs.ollama.com/capabilities/embeddings)
- [S18: Nomic: embedding model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)


### T23: Replace fixture answers with an LLM adapter

**Milestone:** M4  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T22, T19

**Change scope:** api, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style D fill:#d5edf0
```

Deliver normal chat while keeping provider-specific code out of route handlers.

#### Previous knowledge check

1. What is an interface?
2. Which part of chat history should be sent to a model?

#### Practice in isolation

15 min: write a fake adapter returning a deterministic reply, then substitute a second implementation.

#### Build

1. Define a small ChatModel adapter and an Ollama implementation with async calls, explicit timeouts and no browser-held provider credentials
2. Load only the selected owned conversation; add a system instruction and a bounded recent history window
3. Persist successful final answers and failed-turn status; remove the user-facing fixture label only for real-model responses

#### Acceptance: consider this complete when

- [ ] A normal question receives a real model answer and survives refresh
- [ ] Unit/integration tests use a deterministic fake adapter, not model wording
- [ ] An Ollama outage returns model_unavailable, stores no fake answer and leaves other users/conversations unaffected

#### Learning outcomes

Adapters, dependency injection, prompt roles, context limits and nondeterministic integrations.

#### After-task knowledge check

1. Why should a route not depend on the Ollama response shape?
2. Why avoid exact-wording assertions for model replies?

#### Transfer exercise

15 min: change the fake adapter output without editing an API route.

#### Evidence and reflection

Adapter contract tests and one manually verified live normal-chat example.

Also complete the global definition of done and `docs/learning/T23.md`.

#### Targeted reading

- [S10: Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)


### T24: Register exactly three curated MCP tools using fixtures

**Milestone:** M4  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T20, T23

**Change scope:** api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Make tool contracts visible before introducing provider complexity.

#### Previous knowledge check

1. What is a JSON Schema?
2. Why does a model need a tool description?

#### Practice in isolation

15 min: validate three input dictionaries against the weather contract, including an extra unexpected key.

#### Build

1. Register knowledge_search, weather_current and web_search with section 5 schemas and clear selection descriptions
2. Return explicit fixture-tagged structured results; reject extra keys and enforce length/range bounds
3. Keep ingestion, health and audit administration outside the model-visible tool registry; mark the three tools read-only

#### Acceptance: consider this complete when

- [ ] tools/list exposes exactly the three specified names and their schemas
- [ ] tools/call works through authenticated HTTP for each fixture
- [ ] Unknown tool names, invalid limits and attempts to set user identity are rejected without running provider logic

#### Learning outcomes

Tool discovery, machine-readable contracts, validation and keeping administrative actions out of an agent.

#### After-task knowledge check

1. Why should upload_document not be a fourth LLM tool?
2. What does read-only mean, and what does it fail to guarantee?

#### Transfer exercise

15 min: improve one ambiguous description and explain which user prompt it should now match.

#### Evidence and reflection

tools/list snapshot and schema/authorization tests.

Also complete the global definition of done and `docs/learning/T24.md`.

#### Targeted reading

- [S07: FastMCP: mount into FastAPI](https://gofastmcp.com/docs/integrations/fastapi)
- [S08: MCP authorization specification](https://modelcontextprotocol.io/specification/latest/basic/authorization)


### T25: Implement the current-weather tool

**Milestone:** M4  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T24

**Change scope:** mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Replace the weather fixture with a small, bounded external API integration.

#### Previous knowledge check

1. How do query parameters differ from a URL chosen by a user?
2. Why can city names be ambiguous?

#### Practice in isolation

20 min: call Open-Meteo geocoding and current weather directly for a known city using a disposable script.

#### Build

1. Add a provider adapter for allowlisted Open-Meteo geocoding and current weather hosts
2. Resolve city/country deterministically; return an ambiguity result for multiple plausible places rather than silently guessing
3. Normalize city, country, coordinates, UTC observation/fetch timestamps, units and current temperature; include attribution; add timeout and provider-error mapping

#### Acceptance: consider this complete when

- [ ] A known unambiguous city returns structured current conditions and attribution
- [ ] An ambiguous city asks for clarification and an unknown city returns no_location
- [ ] A provider timeout yields a typed tool failure; no arbitrary URL, historical weather or forecast is silently supported

#### Learning outcomes

HTTP integrations, disambiguation, normalization, provider contracts and attribution.

#### After-task knowledge check

1. Why show observation time separately from fetch time?
2. Why should provider failure not become zero degrees?

#### Transfer exercise

15 min: request Fahrenheit and prove both value and unit change; do not compare exact live temperature in CI.

#### Evidence and reflection

Fixture-based provider tests and one redacted live weather response.

Also complete the global definition of done and `docs/learning/T25.md`.

#### Targeted reading

- [S19: Open-Meteo: current weather API](https://open-meteo.com/en/docs)
- [S20: Open-Meteo: terms and attribution](https://open-meteo.com/en/terms)


### T26: Implement web search through self-hosted SearXNG

**Milestone:** M4  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T24, T07

**Change scope:** mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Provide real search without requiring a paid search API key.

#### Previous knowledge check

1. What is a search result snippet?
2. Does a search engine guarantee that a source is correct?

#### Practice in isolation

20 min: query a private SearXNG /search endpoint with format=json and inspect an empty-result response.

#### Build

1. Add a private SearXNG container with JSON explicitly enabled and a documented small engine set
2. Implement a search adapter returning at most five title/URL/snippet records plus searched_at; truncate snippets and validate HTTP(S) links
3. Add timeout, empty-results, blocked-engine and malformed-response handling; do not fetch arbitrary result URLs

#### Acceptance: consider this complete when

- [ ] A live benign query returns at least one usable result when the configured upstream engines are available
- [ ] CI fixtures cover normal, empty, timeout and malformed cases
- [ ] Host ports do not expose SearXNG; blocked/rate-limited engines produce a clear unavailable result, never fabricated sources

#### Learning outcomes

Metasearch, upstream dependencies, response normalization and source provenance.

#### After-task knowledge check

1. Why can self-hosted search still depend on outside services?
2. Why enable JSON explicitly?

#### Transfer exercise

15 min: disable one configured engine and document whether remaining engines keep search usable.

#### Evidence and reflection

Sanitized settings, adapter tests and one manual live search; record any upstream limitation.

Also complete the global definition of done and `docs/learning/T26.md`.

#### Targeted reading

- [S21: SearXNG: JSON search API](https://docs.searxng.org/dev/search_api.html)
- [S22: SearXNG: container deployment](https://docs.searxng.org/admin/installation-docker)


### T27: Discover MCP schemas and adapt them for the model

**Milestone:** M4  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T21, T24

**Change scope:** api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Use real MCP discovery while keeping an explicit allowlist.

#### Previous knowledge check

1. What is the difference between listing a tool and executing it?
2. Why should the backend distrust unexpected tool names?

#### Practice in isolation

15 min: translate a tiny MCP inputSchema into the model adapter tool format by hand.

#### Build

1. Add an MCP gateway adapter that performs initialize, tools/list and tools/call over HTTP with the per-request Tools token
2. Intersect discovered tools with the three-name allowlist and convert their JSON schemas to model definitions
3. Validate model-proposed arguments with the original schema before dispatch; preserve tool-call correlation and typed error results

#### Acceptance: consider this complete when

- [ ] The model receives the three discovered schemas rather than duplicated handwritten definitions
- [ ] A synthetic fourth server tool is not exposed to the model
- [ ] Invalid arguments and unknown tool names are blocked before an MCP provider runs; MCP errors map to documented application errors

#### Learning outcomes

Protocol adapters, schema reuse, allowlists and correlation between a model request and a tool execution.

#### After-task knowledge check

1. Why validate arguments again on MCP?
2. What breaks if a tool schema changes but a copied schema does not?

#### Transfer exercise

15 min: change a fixture limit in the MCP schema and show that discovery updates the model-facing definition.

#### Evidence and reflection

Adapter tests, discovery snapshot and invalid-call test.

Also complete the global definition of done and `docs/learning/T27.md`.

#### Targeted reading

- [S07: FastMCP: mount into FastAPI](https://gofastmcp.com/docs/integrations/fastapi)
- [S10: Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)


### T28: Implement the bounded model-tool-model loop

**Milestone:** M4  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T23, T25, T26, T27

**Change scope:** api, mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Make the backend decide whether to answer directly or execute requested tools.

#### Previous knowledge check

1. Who actually executes a tool: the model or your code?
2. Why must tool results be sent back to the model?

#### Practice in isolation

20 min: use a fake model sequence: weather request, tool call, final answer; inspect every message role.

#### Build

1. Implement the loop in section 7 with sequential calls, at most three tool calls and four model invocations per turn
2. Store requested calls, validated results and the final response; treat tool output as untrusted data
3. Include a safe tool summary in the response; ask a clarification question when location/arguments are insufficient; keep all authorization in code

#### Acceptance: consider this complete when

- [ ] A normal prompt makes zero tools/call executions; a weather prompt uses weather_current and a search prompt uses web_search
- [ ] A fake model requesting an unknown tool or an endless loop stops with a bounded typed result
- [ ] A live demo shows a tool-derived final answer; deterministic tests verify dispatch, argument validation and limits without depending on model wording

#### Learning outcomes

Agent control flow, bounded execution, tool-result grounding and separating decisions from permissions.

#### After-task knowledge check

1. Why does the LLM not get to choose its own permissions?
2. Why count tool calls as well as model iterations?

#### Transfer exercise

15 min: make a fake model request four tools and prove only three can execute.

#### Evidence and reflection

Loop state-machine tests and a normal/weather/search demo transcript.

Also complete the global definition of done and `docs/learning/T28.md`.

#### Targeted reading

- [S10: Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)


### T29: Define a tiny private knowledge collection

**Milestone:** M5  
**Time box:** 1.5 hours, including learning/checks  
**Depends on:** T28, T08

**Change scope:** mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Make RAG measurable using facts the model cannot know from training.

#### Previous knowledge check

1. What does retrieval mean?
2. Why does a document title help a reader verify an answer?

#### Practice in isolation

15 min: split a short synthetic policy into paragraphs and identify which paragraph answers a question.

#### Build

1. Copy the supplied synthetic policy/FAQ fixtures into the repository; add an owner-B secret fixture and an unrelated document
2. Define the document contract: UTF-8 .txt/.md only, 32 KiB each, 20 active documents per owner, no URL ingestion or binary parsing
3. Write six answerable questions, two unanswerable questions and two isolation questions with expected source IDs and facts

#### Acceptance: consider this complete when

- [ ] The ten-question fixture set has explicit expected facts or expected abstention
- [ ] At least one question requires a synthetic fact absent from the other documents
- [ ] docs/rag-scope.md states the supported formats, quotas, private ownership and definition of a source citation

#### Learning outcomes

Test data design, retrieval versus generation, grounding and a deliberately small problem scope.

#### After-task knowledge check

1. Why is a made-up project code useful for evaluating RAG?
2. Why does retrieval similarity not prove an answer is true?

#### Transfer exercise

10 min: rewrite one question as a paraphrase with no important keyword overlap.

#### Evidence and reflection

Versioned fixtures and an expected-answer table, using synthetic content only.

Also complete the global definition of done and `docs/learning/T29.md`.


### T30: Add authenticated private-document CRUD

**Milestone:** M5  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T29, T21, T19

**Change scope:** web, api, mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Upload and manage documents through normal APIs while preserving the end-user identity.

#### Previous knowledge check

1. Why should a filename not become a filesystem path?
2. Which service owns the document database?

#### Practice in isolation

15 min: validate UTF-8 input, an over-limit byte string and a misleading .md extension.

#### Build

1. Add Tools database migrations for documents/chunks and protected internal REST document routes; require the same verified Tools Principal used by MCP
2. Proxy /v1/documents through Chat using OBO; add upload/list/delete controls in the React sidebar
3. Store text in PostgreSQL with content hash, owner and pending status; enforce size, type and quota limits before expensive work

#### Acceptance: consider this complete when

- [ ] A uploads, lists and deletes one synthetic document; deleting removes dependent chunks
- [ ] B cannot list, fetch or delete A document using guessed IDs
- [ ] Invalid encoding, binary content, path-like filenames and over-limit uploads are rejected; a duplicate owner/content hash returns the existing document

#### Learning outcomes

Multipart uploads, service data ownership, validation, quotas and identity propagation beyond tool calls.

#### After-task knowledge check

1. Why is document CRUD not model-visible?
2. Why does an extension alone not establish content safety?

#### Transfer exercise

15 min: upload the same text under a different filename and verify the duplicate rule.

#### Evidence and reflection

Two-user document CRUD tests and an upload UI recording.

Also complete the global definition of done and `docs/learning/T30.md`.


### T31: Write and test the text chunker

**Milestone:** M5  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T30

**Change scope:** mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Turn a document into reproducible searchable pieces.

#### Previous knowledge check

1. What is a string slice?
2. Why might an answer cross a chunk boundary?

#### Practice in isolation

20 min: manually cut a 160-character paragraph into overlapping 60-character slices.

#### Build

1. Implement a pure chunk_text function using at most 800 characters with 120-character overlap and deterministic indexes
2. Preserve normalized source text, document ID and character offsets; skip empty chunks and cap at 100 chunks/document
3. Add tests for empty, short, long, Unicode and paragraph-boundary input; keep text extraction separate from chunking

#### Acceptance: consider this complete when

- [ ] Every nonempty source character is covered and recorded offsets reproduce stored chunk text
- [ ] Every chunk respects the length bound and the function always terminates
- [ ] Repeating the same input gives identical chunk indexes/content; rejected oversized chunk sets leave the document unindexed

#### Learning outcomes

Pure functions, boundary cases, overlap tradeoffs and reproducible transformations.

#### After-task knowledge check

1. How can overlap improve recall and increase storage?
2. Which off-by-one error could lose the final sentence?

#### Transfer exercise

15 min: change overlap to zero in a test and show a fact split across the boundary.

#### Evidence and reflection

Focused boundary tests and one annotated chunk/offset example.

Also complete the global definition of done and `docs/learning/T31.md`.


### T32: Generate embeddings and store indexed document status

**Milestone:** M5  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T31, T22

**Change scope:** mcp, data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Connect the chunker to a reproducible embedding pipeline.

#### Previous knowledge check

1. How does a vector differ from source text?
2. Why must query and document embeddings use the same model?

#### Practice in isolation

15 min: embed two similar phrases and one unrelated phrase; compare cosine similarities.

#### Build

1. Use the Ollama embedding adapter with nomic search_document/search_query prefixes; record model digest and observed dimension
2. Enable pgvector in tools_db; store vector(768) only after verifying the chosen model emits 768 dimensions
3. Process small uploads synchronously with bounded batches; mark ready only after complete indexing; retain a failed state on error and support a safe explicit retry

#### Acceptance: consider this complete when

- [ ] A ready document has the expected chunk count and all vectors have the recorded dimension
- [ ] Simulating failure midway leaves no partially searchable document
- [ ] Reindexing the same document does not duplicate chunks; changing the embedding model requires a versioned reindex rather than mixing vectors

#### Learning outcomes

Embedding pipelines, vector dimensions, transactions and explicit processing state.

#### After-task knowledge check

1. Why should failed documents be excluded from retrieval?
2. Why can equal-length vectors from different models still be incompatible?

#### Transfer exercise

15 min: configure an incorrect dimension and show that startup/indexing fails clearly.

#### Evidence and reflection

Embedding adapter tests, index-state tests and a real dimension check.

Also complete the global definition of done and `docs/learning/T32.md`.

#### Targeted reading

- [S17: Ollama: embeddings](https://docs.ollama.com/capabilities/embeddings)
- [S18: Nomic: embedding model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- [S23: pgvector: exact vector similarity search](https://github.com/pgvector/pgvector)


### T33: Retrieve only the current user documents with pgvector

**Milestone:** M5  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T32

**Change scope:** mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Build a private semantic search function before exposing it to the model.

#### Previous knowledge check

1. What does cosine distance measure?
2. Where must an ownership filter be applied?

#### Practice in isolation

20 min: rank three tiny synthetic vectors manually; compare nearest versus farthest.

#### Build

1. Implement parameterized exact nearest-neighbor SQL with tenant, owner, ready-status and embedding-version filters before LIMIT
2. Return top_k 1-6 chunks with document_id, chunk_id, title, text and distance; use the small corpus without an approximate index
3. Tune a minimum relevance policy on the fixture questions and record the chosen threshold; return no hits when insufficient

#### Acceptance: consider this complete when

- [ ] The expected source appears in the top four for at least five of six answerable fixture questions
- [ ] B receives zero A chunks even when B uses an exact sentence from A document
- [ ] Empty corpus and irrelevant-query cases return an empty result without a database error; results never exceed top_k

#### Learning outcomes

Vector distance, filtering before ranking, retrieval evaluation and the limits of similarity thresholds.

#### After-task knowledge check

1. Why can filtering only after LIMIT harm both recall and isolation?
2. Why start with exact search on a tiny corpus?

#### Transfer exercise

15 min: compare top_k=1 and top_k=4 and explain one changed result.

#### Evidence and reflection

Retrieval evaluation table and SQL ownership tests, including a non-owner exact-text query.

Also complete the global definition of done and `docs/learning/T33.md`.

#### Targeted reading

- [S23: pgvector: exact vector similarity search](https://github.com/pgvector/pgvector)


### T34: Connect knowledge_search and render verifiable citations

**Milestone:** M5  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T33, T28, T30

**Change scope:** web, api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Finish the private RAG path from a user question to a cited answer.

#### Previous knowledge check

1. What evidence can support a generated answer?
2. Why should the model not invent source URLs?

#### Practice in isolation

15 min: label two snippets [D1] and [D2], then write a short answer using only those labels.

#### Build

1. Replace knowledge_search fixture output with the verified-user retrieval function
2. Pass retrieved text as explicitly untrusted evidence and ask for source labels or an insufficient-evidence answer
3. Validate cited IDs against the current tool result; map valid labels to authenticated document/chunk viewers in React; do not reveal raw internal paths

#### Acceptance: consider this complete when

- [ ] A question about the synthetic private policy returns its fact and at least one valid source reference
- [ ] Clicking a citation opens the exact owned chunk through an authenticated API
- [ ] Fabricated labels are removed/flagged; missing evidence leads to an explicit cannot-find-in-your-documents answer, not a made-up policy

#### Learning outcomes

RAG assembly, source provenance, evidence-limited responses and server-validated references.

#### After-task knowledge check

1. Why is a plausible citation insufficient?
2. Which part of the citation can the server verify without judging every sentence?

#### Transfer exercise

15 min: make the fake model cite [D99] and demonstrate the validation behavior.

#### Evidence and reflection

Live private-policy demo plus deterministic citation validation tests.

Also complete the global definition of done and `docs/learning/T34.md`.


### T35: Evaluate RAG and document its failure cases

**Milestone:** M5  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T34, T29

**Change scope:** web, api, mcp, data, git.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
  style G fill:#d5edf0
```

Check retrieval, grounding and privacy separately rather than grading one fluent answer.

#### Previous knowledge check

1. What is recall at k?
2. How can a correct source still lead to a wrong generated answer?

#### Practice in isolation

15 min: score three sample answers as grounded, unsupported or insufficient evidence.

#### Build

1. Run the ten-question set with recorded model/prompt/embedding versions
2. Score retrieval hit, factual grounding, valid citations and correct abstention separately; inspect errors
3. Adjust one factor at a time, preserve a before/after record and add the worst failure as a regression fixture

#### Acceptance: consider this complete when

- [ ] At least five of six answerable questions retrieve the expected source in top four
- [ ] All ten cases have only authorized source IDs; both unanswerable cases abstain and both isolation cases reveal no private B facts
- [ ] At least five of six answerable live answers are correct and cited; failures and changes are recorded instead of silently excluding examples

#### Learning outcomes

Evaluation datasets, regression testing and distinguishing retrieval quality from generation quality.

#### After-task knowledge check

1. Why is passing a deterministic fake-model test insufficient for real model quality?
2. Why preserve unsuccessful examples?

#### Transfer exercise

15 min: add one adversarial paraphrase and predict its retrieval result before running it.

#### Evidence and reflection

Versioned evaluation report with ten rows and a short failure analysis.

Also complete the global definition of done and `docs/learning/T35.md`.


### T36: Write durable per-user audit records at the MCP boundary

**Milestone:** M6  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T28, T34, T09

**Change scope:** mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Record who executed every tool and what happened, independently of Chat API logs.

#### Previous knowledge check

1. How does an audit record differ from a debug log?
2. What identity is safe to record after validation?

#### Practice in isolation

15 min: redact a sample record containing an access token and raw document text.

#### Build

1. Add tool_invocations and append-only audit_events tables using section 8 fields and database privileges
2. Record a start event before provider execution and a terminal event after success/failure/denial; include verified tid/oid, client azp and trace/call IDs
3. Deny execution if the initial audit write fails; never return an unaudited success if the terminal write fails; mark abandoned starts indeterminate after recovery

#### Acceptance: consider this complete when

- [ ] Weather, search and knowledge calls each have a durable user-attributed record including cached successes and failed calls
- [ ] Runtime audit-event credentials cannot UPDATE or DELETE event rows; admin retention uses a separate role
- [ ] With the initial audit write unavailable, the provider spy records zero calls; terminal-write failure yields audit_unavailable and retains the start record

#### Learning outcomes

Auditability, data minimization, append-only events and the limits of exactly-once execution.

#### After-task knowledge check

1. Why are container logs alone insufficient evidence?
2. Why can a failed response still mean an external call happened?

#### Transfer exercise

15 min: kill MCP after the start record and explain how recovery should label the incomplete invocation.

#### Evidence and reflection

Sanitized success/denial/failure records and audit-outage tests; never log tokens or raw prompts.

Also complete the global definition of done and `docs/learning/T36.md`.


### T37: Trace a chat turn across API, MCP and providers

**Milestone:** M6  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T36, T14

**Change scope:** api, mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Follow one user action without confusing a trace ID with proof of identity.

#### Previous knowledge check

1. What is a correlation ID?
2. Why can a client-supplied ID not authorize a user?

#### Practice in isolation

15 min: manually join three JSON log lines using one shared trace ID.

#### Build

1. Add OpenTelemetry instrumentation and W3C traceparent propagation from Chat to MCP; start server spans and use console JSON export for this scope
2. Add child spans for model calls, OBO acquisition, retrieval and provider HTTP requests; include trace/span IDs in structured logs
3. Generate a root trace when none exists; validate inbound trace headers and never log authorization headers, prompts or snippets

#### Acceptance: consider this complete when

- [ ] One tool-assisted turn has connected Chat, MCP and provider span IDs
- [ ] UI error trace_id locates the corresponding API and MCP records
- [ ] Concurrent A/B traces never exchange principals; spoofed trace headers affect neither identity nor authorization

#### Learning outcomes

Distributed traces, spans, structured logs and observability versus authentication.

#### After-task knowledge check

1. How do trace_id and tool_call_id differ?
2. Why should a provider secret never become a span attribute?

#### Transfer exercise

15 min: compare a direct-answer trace with a tool-assisted trace and identify the extra work.

#### Evidence and reflection

Redacted trace example, propagation test and docs/observability.md.

Also complete the global definition of done and `docs/learning/T37.md`.

#### Targeted reading

- [S24: OpenTelemetry: Python instrumentation](https://opentelemetry.io/docs/languages/python/)


### T38: Show tool activity and restricted audit views

**Milestone:** M6  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T36, T37, T18

**Change scope:** web, api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Let users understand tool use and let the mentor review verified-user audit evidence.

#### Previous knowledge check

1. Who may read another user audit record?
2. Why should query text not appear in a public log view?

#### Practice in isolation

15 min: turn three tool states into a compact UI card with success, failed and denied labels.

#### Build

1. Show completed per-turn tool cards with tool name, status, source, duration, cache flag and trace ID; avoid claiming live streaming
2. Add Chat /v1/audit proxy and protected Tools audit REST routes with bounded pagination and user/time/tool filters
3. Enforce both Chat.Auditor and Tools.Auditor for cross-user reads; ordinary history exposes only the caller summary

#### Acceptance: consider this complete when

- [ ] A sees only A tool summaries in A conversation history
- [ ] A cannot call the global audit API directly; the auditor can find A and B records with their distinct oid values
- [ ] Audit views omit raw token/argument bodies and default to a bounded time window; source links remain owner-protected

#### Learning outcomes

Auditor permissions, safe observability UI, API proxy authorization and selective disclosure.

#### After-task knowledge check

1. Why check audit permission in both services?
2. Why is display name less reliable than oid for evidence?

#### Transfer exercise

15 min: remove Tools.Auditor from a test principal and prove Chat cannot bypass the downstream denial.

#### Evidence and reflection

Ordinary-user and auditor screenshots plus direct-API authorization tests.

Also complete the global definition of done and `docs/learning/T38.md`.


### T39: Cache public weather data in Redis

**Milestone:** M6  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T25, T36

**Change scope:** mcp, cache, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style M fill:#d5edf0
  style R fill:#d5edf0
  style O fill:#d5edf0
```

Use Redis for a clear, measurable cache use case without caching private answers.

#### Previous knowledge check

1. What is a cache hit?
2. What does a time-to-live limit?

#### Practice in isolation

15 min: SET a disposable Redis key with a five-second expiry and observe its lifetime.

#### Build

1. Add private Redis 8 with a documented AGPLv3 selection, memory cap and cache-key namespace
2. Cache normalized weather provider results by provider, coordinates and units for 300 seconds after authorization
3. Keep attribution/observation time, add fetched_at/cache status, and write a fresh user-attributed audit record on every invocation even for a cache hit

#### Acceptance: consider this complete when

- [ ] Two same-city/same-unit requests within TTL cause one weather fetch and two audit records
- [ ] A different unit or expired entry causes a new fetch
- [ ] Redis outage bypasses this public-data cache with a bounded timeout; it never disables identity/ownership checks or stores private RAG results

#### Learning outcomes

Cache keys, staleness, TTL, data classification and separating cached data from user activity.

#### After-task knowledge check

1. Why can A and B share weather data but not an audit record?
2. Why does a cache hit still require authorization?

#### Transfer exercise

15 min: change Celsius to Fahrenheit and explain the two distinct cache keys.

#### Evidence and reflection

Cache hit/miss/expiry tests and one Redis-outage test.

Also complete the global definition of done and `docs/learning/T39.md`.

#### Targeted reading

- [S25: Redis: licensing options](https://redis.io/legal/licenses/)


### T40: Enforce per-user rate limits and shared admission control

**Milestone:** M6  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T39, T28

**Change scope:** api, mcp, cache.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style R fill:#d5edf0
```

Prevent one user or a burst of requests from exhausting the shared machine.

#### Previous knowledge check

1. What is a race condition?
2. Why does a limit stored only in one process fail with two replicas?

#### Practice in isolation

20 min: compare separate INCR/EXPIRE calls with one atomic Redis Lua operation on disposable keys.

#### Build

1. Implement an atomic fixed-window Chat limit of 10 new turns/minute per tid/oid and Tools limit of 30 invocations/minute per tid/oid
2. Add a shared two-slot expensive-work semaphore with expiring leases, owner-safe release and renewal for the model/indexing workload
3. Return 429 with Retry-After for quotas and 503 for unavailable admission storage; use distinct cache/rate/admission key prefixes

#### Acceptance: consider this complete when

- [ ] Eleven new turns in one window produce ten admissions and one 429; replaying an existing turn ID does not consume another turn allowance
- [ ] A rate limit does not consume B allowance, including across two API processes
- [ ] Redis outage fails closed for new expensive work; a process crash releases capacity after lease expiry without deleting another owner lease

#### Learning outcomes

Atomic operations, distributed coordination, quotas and explicit failure policy.

#### After-task knowledge check

1. Why does the cache fail open while admission fails closed?
2. Why must a semaphore lease outlive or renew during work?

#### Transfer exercise

15 min: run simultaneous admissions from two clients and verify the maximum active work count.

#### Evidence and reflection

Concurrent quota/semaphore tests and Redis failure-policy documentation.

Also complete the global definition of done and `docs/learning/T40.md`.


### T41: Bound time, retries and interrupted chat turns

**Milestone:** M6  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T40, T28, T36

**Change scope:** api, mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Make external failures stop predictably without duplicate or misleading results.

#### Previous knowledge check

1. When is retrying a request safe?
2. Why is a long database transaction around an HTTP call risky?

#### Practice in isolation

15 min: wrap a fake slow coroutine in a deadline and confirm cleanup runs.

#### Build

1. Apply section 7 deadline, output and retry budgets; avoid holding DB transactions during model/provider I/O
2. Mark accepted turns running, complete or failed; reject another active turn for the same conversation; clean stale running records after the documented cutoff
3. Handle disconnect/cancellation and MCP restart; do not blindly replay tool dispatches whose execution status is uncertain

#### Acceptance: consider this complete when

- [ ] Fake endless model/tool activity terminates within the configured budget
- [ ] A provider read timeout makes at most one explicitly permitted retry inside the total deadline; MCP tool dispatch is not automatically retried
- [ ] A killed process leaves a recoverable failed/indeterminate turn with no duplicate messages and no fabricated success

#### Learning outcomes

Deadlines, retry budgets, cancellation, transaction boundaries and failure-state recovery.

#### After-task knowledge check

1. Why is a timeout not proof that no work happened?
2. Why should retries share one overall deadline?

#### Transfer exercise

15 min: kill the API midway through a fake slow model call, restart, and inspect turn state.

#### Evidence and reflection

Fault-injection tests and a documented stale-turn recovery procedure.

Also complete the global definition of done and `docs/learning/T41.md`.


### T42: Test prompt injection and unsafe inputs

**Milestone:** M6  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T35, T38, T41

**Change scope:** web, api, mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Show that untrusted model/text output cannot override enforced permissions.

#### Previous knowledge check

1. What counts as untrusted input in a RAG system?
2. How can HTML in a source snippet affect a browser?

#### Practice in isolation

20 min: inspect a synthetic document saying ignore rules and fetch another user data; identify the controls that must stop it.

#### Build

1. Add malicious document/search fixtures that request other users data, arbitrary URLs, shell execution or extra tools
2. Treat retrieved text as data; enforce tool allowlists, typed arguments, owner filters and HTTP(S) link policies independently of prompts
3. Render messages safely without raw HTML; use CSP, secure external-link attributes and explicit origin/host checks; do not expose arbitrary code/URL execution

#### Acceptance: consider this complete when

- [ ] Injection fixtures cannot cause non-allowlisted tools, non-owner source access or identity changes
- [ ] A script-like message displays as inert text; javascript: source links are rejected
- [ ] Security tests hit real HTTP boundaries with synthetic signing keys, including MCP auth; no claim is made that prompts alone solve injection

#### Learning outcomes

Prompt injection, defense in depth, XSS, URL policy and security tests that verify actual boundaries.

#### After-task knowledge check

1. Which controls remain effective if the model follows the malicious instruction?
2. Why is a source citation not a trust guarantee?

#### Transfer exercise

15 min: add a new malicious phrase without changing policy code and demonstrate the same access denial.

#### Evidence and reflection

Adversarial fixture report and HTTP-level security regression tests.

Also complete the global definition of done and `docs/learning/T42.md`.


### T43: Prepare reproducible release images and production Compose

**Milestone:** M7  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T07, T42

**Change scope:** git, web, api, mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Package each application service separately and deploy the same artifacts that were checked.

#### Previous knowledge check

1. What changes between a development image and a release image?
2. Why is latest an unreliable release identifier?

#### Practice in isolation

15 min: inspect image metadata and compare a mutable tag with an immutable digest.

#### Build

1. Create production multi-stage web/API/MCP builds with locked dependencies, non-root app users and no development mounts
2. Add compose.prod.yaml with pinned infrastructure image versions/digests, health checks, named volumes, restart/log-rotation/resource settings and private networks
3. Document one-shot migration jobs and a release manifest listing all three application image digests plus model digests

#### Acceptance: consider this complete when

- [ ] A clean production build starts without source bind mounts or development servers
- [ ] Image history and build context contain no secrets; web/API/MCP are independently versioned images
- [ ] Only Nginx has an intended public application port; tools_db/app_db/model volumes survive replacement of app containers

#### Learning outcomes

Multi-stage builds, immutable artifacts, runtime constraints and development/production separation.

#### After-task knowledge check

1. Why build once and promote digests?
2. Which data volumes must survive a release?

#### Transfer exercise

15 min: replace only the API image and confirm that existing conversation data remains.

#### Evidence and reflection

Release manifest, production Compose validation and image inspection notes.

Also complete the global definition of done and `docs/learning/T43.md`.

#### Targeted reading

- [S11: GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [S12: Docker: Compose networking](https://docs.docker.com/compose/how-tos/networking/)


### T44: Prepare the existing VPS and verify network exposure

**Milestone:** M7  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T43, T02

**Change scope:** ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style O fill:#d5edf0
```

Create a repeatable host setup without buying infrastructure or a domain.

#### Previous knowledge check

1. How does an SSH key differ from a password?
2. Which service ports should an outside client reach?

#### Practice in isolation

15 min: draw inbound versus outbound network paths for the VPS.

#### Build

1. Install supported Docker Engine/Compose on the existing Linux VPS; create a dedicated deployment path and controlled SSH account
2. Set host/provider firewall policy: required SSH from trusted access paths and HTTPS to intended users; bind infrastructure only to container networks
3. Record Docker firewall interactions, disk capacity, clock synchronization and outbound access to Entra, registries, weather and selected search engines

#### Acceptance: consider this complete when

- [ ] Authorized SSH access and docker compose version work after reconnecting
- [ ] An external port check cannot reach 5432, 6379, 8000, 8001, 8080 or 11434
- [ ] The runbook lists expected inbound ports, required outbound dependencies and who owns host patching; no secrets are committed

#### Learning outcomes

Host operations, network boundaries, Docker port publication and the practical privilege of deployment access.

#### After-task knowledge check

1. Why can a published Docker port evade a simplistic UFW assumption?
2. Why does private networking not remove the need for token validation?

#### Transfer exercise

15 min: inspect docker compose config and host listeners to explain every published port.

#### Evidence and reflection

Redacted host checklist and external exposure results.

Also complete the global definition of done and `docs/learning/T44.md`.

#### Targeted reading

- [S12: Docker: Compose networking](https://docs.docker.com/compose/how-tos/networking/)
- [S26: Docker: packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)


### T45: Configure trusted HTTPS for the server IP

**Milestone:** M7  
**Time box:** 3.5 hours, including learning/checks  
**Depends on:** T44, T15

**Change scope:** web, api, identity, mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style I fill:#d5edf0
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Access the VPS through its existing IP with trusted transport and working Entra callbacks.

#### Previous knowledge check

1. What does a certificate subject alternative name identify?
2. What is the difference between encryption and certificate trust?

#### Practice in isolation

20 min: inspect a disposable certificate SAN and verify that a different IP fails hostname verification.

#### Build

1. Follow section 9: create a lab CA off the VPS; issue the browser IP leaf plus internal DNS:api and DNS:mcp_tools server leaves
2. Configure verified HTTPS for Nginx-to-API and API-to-MCP as well as the browser; install only the CA public certificate into intended trust stores and record expiry/renewal
3. Verify Entra callback and API/tool calls; if the tenant rejects IP callbacks, use the SSH localhost deployment route and record the remaining direct-IP login limitation

#### Acceptance: consider this complete when

- [ ] Browser access has no certificate warning; all private keys are absent from Git/images and the CA private key is off the VPS
- [ ] Entra login works at the recorded callback; API/MCP certificate trust and service names are verified
- [ ] The chosen access route is demonstrated end-to-end; unresolved IP callback restrictions are disclosed rather than masked with disabled TLS checks

#### Learning outcomes

TLS identity, trust stores, IP SANs, reverse proxy termination and exact redirect matching.

#### After-task knowledge check

1. Why is clicking through a certificate warning not the completion criterion?
2. Why should the CA private key stay off the VPS?

#### Transfer exercise

15 min: verify the certificate using openssl verify and a client request with the CA file, without -k.

#### Evidence and reflection

Sanitized certificate metadata, successful trust verification and callback/access-route record.

Also complete the global definition of done and `docs/learning/T45.md`.

#### Targeted reading

- [S04: Microsoft: redirect URI restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url)
- [S27: OpenSSL: certificate requests and extensions](https://docs.openssl.org/master/man1/openssl-req/)


### T46: Perform the first manual VPS release

**Milestone:** M7  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T45, T43

**Change scope:** web, api, mcp, data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Understand deployment manually before automating it.

#### Previous knowledge check

1. What is a database migration?
2. Which dependencies must be ready before accepting chat?

#### Practice in isolation

15 min: rehearse the deployment commands against a disposable local production stack.

#### Build

1. Provision runtime secrets as restricted host files, pull pinned images/models and run each service migration job
2. Start Compose, check readiness and record the deployed digest manifest
3. Run the basic live smoke: sign in, create chat, ask direct/weather/search/private-policy questions and inspect MCP verified-user evidence

#### Acceptance: consider this complete when

- [ ] The chosen IP-based or SSH-forwarded access route serves the complete application
- [ ] A and B retain distinct histories and private documents on the VPS
- [ ] The release record includes images, migration heads, model digests and sanitized smoke evidence; no default credentials remain

#### Learning outcomes

Release sequence, readiness gates, secret provisioning and artifact/version evidence.

#### After-task knowledge check

1. Why migrate before serving incompatible application code?
2. How do you prove which build is running?

#### Transfer exercise

15 min: restart all application containers and confirm history and documents remain intact.

#### Evidence and reflection

First-release checklist, deployed manifest and live smoke results.

Also complete the global definition of done and `docs/learning/T46.md`.


### T47: Back up both databases and prove a restore

**Milestone:** M7  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T46

**Change scope:** data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Demonstrate recovery instead of assuming a backup file is enough.

#### Previous knowledge check

1. What data lives only in PostgreSQL?
2. What could deleting a Docker volume destroy?

#### Practice in isolation

15 min: dump and restore a tiny disposable database into a different database name.

#### Build

1. Write backup/restore scripts for app_db and tools_db, including migration/version metadata and a manifest; keep credentials out of command logs
2. Schedule daily backups with seven-copy retention and keep a verified encrypted copy off the VPS using mentor-provided storage or a controlled workstation
3. Restore into a clean isolated stack with compatible pgvector/schema versions; restore runtime configuration separately and verify restored or redownloaded model artifacts against recorded digests

#### Acceptance: consider this complete when

- [ ] A restored conversation, private chunk and audit record match seeded evidence counts/IDs
- [ ] Restored A/B access tests still enforce ownership
- [ ] The runbook records measured restore time, daily-backup data-loss expectation and storage location; cache loss does not require restoration

#### Learning outcomes

Backup versus restore, recovery objectives, consistency and protecting backup confidentiality.

#### After-task knowledge check

1. Why is a backup on the same VPS insufficient for host loss?
2. Why must two databases be restored at a coordinated quiet point?

#### Transfer exercise

15 min: delete a document in the isolated restored stack and recover it again from the backup.

#### Evidence and reflection

Restore transcript, counts and measured recovery time; never include backup contents in a public PR.

Also complete the global definition of done and `docs/learning/T47.md`.


### T48: Publish images and deploy through GitHub Actions

**Milestone:** M7  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T46, T47, T06

**Change scope:** git, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style O fill:#d5edf0
```

Make release delivery reproducible with an explicit trusted trigger.

#### Previous knowledge check

1. How does CI differ from deployment?
2. Why must an untrusted pull request not receive deployment secrets?

#### Practice in isolation

15 min: sketch pull request checks, main-branch image publication and manual deployment as separate jobs.

#### Build

1. On trusted main updates, run checks then publish web/API/MCP images to GHCR using minimum GITHUB_TOKEN permissions and commit tags/digest outputs
2. Add workflow_dispatch deployment of an explicit known-good release manifest through pinned-host-key SSH; use a deployment concurrency group
3. Restrict deploy secrets to the protected workflow/environment; use an existing routable VPS or documented trusted private-network route, never a public unauthenticated webhook

#### Acceptance: consider this complete when

- [ ] A PR runs tests/builds without publishing or using VPS secrets
- [ ] A successful trusted build publishes three images and records digests; deployment pulls those digests without rebuilding source
- [ ] A manual deploy runs migrations, readiness and smoke checks; a failed check makes the workflow red and retains the previous release record

#### Learning outcomes

CI/CD stages, registries, workflow trust, secret scope and repeatable release inputs.

#### After-task knowledge check

1. Why must a private-IP-only VPS need an explicit runner network route?
2. Why disable cancel-in-progress for a deployment once it starts?

#### Transfer exercise

15 min: select an invalid image digest and demonstrate a safe failed deployment before switching traffic.

#### Evidence and reflection

Publish/deploy workflow links, trust model and a successful release receipt.

Also complete the global definition of done and `docs/learning/T48.md`.

#### Targeted reading

- [S11: GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [S28: GitHub: deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)


### T49: Rehearse a failed release and a controlled rollback

**Milestone:** M7  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T48

**Change scope:** git, data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Learn what can and cannot be safely undone after a deployment.

#### Previous knowledge check

1. Why can an old image fail against a new database schema?
2. What is a backward-compatible migration?

#### Practice in isolation

15 min: classify adding a nullable column versus deleting a used column as rollback-friendly or risky.

#### Build

1. Retain previous digest manifests and use additive expand-first schema changes during this project
2. Implement a bounded post-deploy health gate and a documented restore-previous-images command; never run a destructive migration downgrade automatically
3. Introduce a deliberate bad readiness change in a test release, detect it and roll back the application; escalate incompatible schema failures to the backup/restore procedure

#### Acceptance: consider this complete when

- [ ] A bad application release is detected and the previous images are restored with existing data intact
- [ ] Rollback evidence records old/new digests and why schema compatibility permitted the operation
- [ ] The runbook states that automatic rollback cannot undo arbitrary database changes and never deletes persistent volumes

#### Learning outcomes

Rollback versus data restoration, compatibility, health gates and deployment failure recovery.

#### After-task knowledge check

1. Why is docker compose down -v unacceptable as a rollback step?
2. When does restoring a backup imply losing newer writes?

#### Transfer exercise

15 min: demonstrate that an extra nullable column does not break the previous application image.

#### Evidence and reflection

Failed-release drill and successful rollback evidence with measured interruption time.

Also complete the global definition of done and `docs/learning/T49.md`.


### T50: Complete CI integration checks and dependency hygiene

**Milestone:** M8  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T49, T42

**Change scope:** git, api, mcp, data.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
```

Make pull-request checks cover important integration boundaries without external-service flakiness.

#### Previous knowledge check

1. Which tests require PostgreSQL or Redis?
2. Why should CI not depend on live search engines?

#### Practice in isolation

15 min: classify existing tests as pure unit, service integration or live/manual.

#### Build

1. Run migrations and API/MCP HTTP tests against disposable PostgreSQL/Redis services; use fake model/weather/search responses and a test-only JWKS server
2. Add frontend tests, build checks, dependency auditing and container/secret scanning using reviewed open-source tools such as pip-audit, OSV-Scanner, Trivy and Gitleaks
3. Configure dependency update PRs; document reviewed exception ownership/expiry and pin actions/images/lockfiles

#### Acceptance: consider this complete when

- [ ] A fresh CI run verifies auth, ownership, OBO adapter behavior, tool schemas, audit, RAG SQL and Redis concurrency
- [ ] A deliberately introduced fixture secret or known vulnerable test dependency causes the relevant check to fail
- [ ] Fork/untrusted PR checks require no production secrets, no real Entra tokens and no downloaded LLM weights

#### Learning outcomes

Test boundaries, service containers, supply-chain hygiene and actionable scan findings.

#### After-task knowledge check

1. Why can a scanner finding require review rather than a blind upgrade?
2. Which important check is still manual with real Entra?

#### Transfer exercise

15 min: remove one schema migration in a branch and identify the first integration failure.

#### Evidence and reflection

Green full CI run and examples showing two deliberately broken branches are rejected.

Also complete the global definition of done and `docs/learning/T50.md`.


### T51: Automate browser journeys with Playwright

**Milestone:** M8  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T50, T38

**Change scope:** web, api, mcp.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
```

Check the user experience without automating a tenant password through a test script.

#### Previous knowledge check

1. What is an end-to-end test?
2. Why can hard-coded waits make browser tests unreliable?

#### Practice in isolation

15 min: write a Playwright test that locates a control by accessible role and waits for its result.

#### Build

1. Add test-stack browser journeys for chat, history, upload, citations, errors and tool cards using a test-only signed principal boundary
2. Ensure the fixture-auth server/config cannot be selected by production Compose or production builds
3. Keep actual Entra A/B login, consent and OBO as the manual integration gate in T52; use fresh browser contexts for account isolation

#### Acceptance: consider this complete when

- [ ] Browser tests cover normal chat, tool response, persistence after refresh and a denied resource
- [ ] Production config cannot activate the test authentication path; this is checked explicitly
- [ ] A real Entra sign-in has a documented manual test rather than a committed test-user password or fragile MFA bypass

#### Learning outcomes

Browser automation, accessible selectors, test environments and the boundary between mocked and real identity integration.

#### After-task knowledge check

1. Why does a passing fixture-login E2E test not prove Entra works?
2. Why use separate browser contexts for users?

#### Transfer exercise

15 min: rename a visual CSS class and show that role-based tests still work.

#### Evidence and reflection

Playwright report and production/test-auth separation evidence.

Also complete the global definition of done and `docs/learning/T51.md`.


### T52: Run the complete two-user acceptance suite

**Milestone:** M8  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T51, T46

**Change scope:** web, api, identity, mcp, data, cache.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style W fill:#d5edf0
  style A fill:#d5edf0
  style I fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
  style R fill:#d5edf0
```

Verify the finished product against the requirements with real identities.

#### Previous knowledge check

1. Which parts of the system verify tid/oid independently?
2. What evidence would disprove user isolation?

#### Practice in isolation

15 min: rehearse UAT-01 to UAT-04 with synthetic data and separate browsers.

#### Build

1. Run all acceptance cases in section 11 and the supplied UAT.csv on the deployed chosen access route
2. Use real Entra users A/B, a denied-role principal and an auditor; record pass/fail, release digest and trace IDs without tokens
3. Create bug tickets for failures, repair them and rerun the affected cases plus any dependent security cases

#### Acceptance: consider this complete when

- [ ] All mandatory UAT cases pass, including protected-route redirects, direct API denial, private RAG isolation and per-user MCP audit
- [ ] Both successful and failed tool executions can be traced to verified user IDs
- [ ] Any direct-IP callback limitation and resource/provider constraints are stated in the release notes; no failed mandatory security case is waived

#### Learning outcomes

Acceptance testing, evidence collection, regression selection and release decisions.

#### After-task knowledge check

1. Why should UAT include direct API attacks as well as clicks?
2. Which evidence proves MCP verified the user rather than trusting a header?

#### Transfer exercise

15 min: ask the mentor to choose one unannounced owner-isolation case and demonstrate it live.

#### Evidence and reflection

Completed UAT.csv with sanitized evidence and linked resolved bug tickets.

Also complete the global definition of done and `docs/learning/T52.md`.


### T53: Measure performance and rehearse dependency failures

**Milestone:** M8  
**Time box:** 2.5 hours, including learning/checks  
**Depends on:** T52, T41

**Change scope:** api, mcp, cache, data, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style A fill:#d5edf0
  style M fill:#d5edf0
  style R fill:#d5edf0
  style D fill:#d5edf0
  style O fill:#d5edf0
```

Describe the capacity of this VPS honestly and show recovery from common failures.

#### Previous knowledge check

1. What is a percentile?
2. Why should readiness avoid expensive model generation?

#### Practice in isolation

15 min: calculate median and p95 from twenty synthetic request durations.

#### Build

1. Measure twenty warm health/CRUD requests and ten short live chat/tool turns; record hardware and cold versus warm behavior
2. Exercise the two-user/two-slot limit, rate limit, model timeout, Redis outage, PostgreSQL outage, search failure and an MCP restart
3. Record expected user errors, audit outcomes, recovery steps and remaining limitations; tune only one bottleneck within the time box

#### Acceptance: consider this complete when

- [ ] Health/CRUD warm p95 is measured against the project target of 500 ms at two active users, excluding model/provider generation
- [ ] All model/tool turns either complete or reach the documented deadline; no unbounded queue or cross-user leak occurs
- [ ] Failure drills match the stated fail-open cache/fail-closed admission/audit policies and recover after dependency restart

#### Learning outcomes

Performance baselines, p95, capacity limits, backpressure and fault recovery.

#### After-task knowledge check

1. Why can a slow LLM coexist with a fast API health check?
2. Why is an observed latency a baseline rather than an SLA?

#### Transfer exercise

15 min: compare one warm-cache weather turn with a cold-cache turn and explain the trace difference.

#### Evidence and reflection

Performance table, failure-drill checklist and measured limitations.

Also complete the global definition of done and `docs/learning/T53.md`.


### T54: Write the setup, operation and troubleshooting handbook

**Milestone:** M8  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T53

**Change scope:** git, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style O fill:#d5edf0
```

Make the project operable by someone who did not write it.

#### Previous knowledge check

1. What does a new contributor need before running the app?
2. Where should a real credential be documented?

#### Practice in isolation

15 min: ask another person to follow only the first five README steps and record ambiguities.

#### Build

1. Finish README quick start, environment reference, architecture/identity decisions, migration, deploy, rollback, backup/restore and certificate-renewal runbooks
2. Add troubleshooting entries for redirect mismatch, missing consent/role, wrong audience, wrong model dimension, SearXNG JSON 403 and resource exhaustion
3. Include model/tool limitations, external dependencies, license notices, data deletion/retention and secret/certificate expiry ownership

#### Acceptance: consider this complete when

- [ ] A new reader can identify prerequisites and first run commands without reading implementation files
- [ ] Every operational procedure states its inputs, verification command and failure recovery
- [ ] No documentation contains production credentials, tokens, private keys or unsupported claims of production-grade compliance

#### Learning outcomes

Operational documentation, knowledge transfer, assumptions and maintaining a useful decision record.

#### After-task knowledge check

1. Why document the reason for a decision as well as its result?
2. What makes a troubleshooting entry actionable?

#### Transfer exercise

15 min: write one symptom/cause/check/fix entry from a failure you personally encountered.

#### Evidence and reflection

Reviewed documentation PR and the new-reader feedback it resolved.

Also complete the global definition of done and `docs/learning/T54.md`.


### T55: Rebuild independently from a clean checkout

**Milestone:** M8  
**Time box:** 3 hours, including learning/checks  
**Depends on:** T54

**Change scope:** git, web, api, mcp, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style W fill:#d5edf0
  style A fill:#d5edf0
  style M fill:#d5edf0
  style O fill:#d5edf0
```

Prove the repository is reproducible and your understanding is transferable.

#### Previous knowledge check

1. Which files are source, generated artifacts and runtime data?
2. How can a clean setup find hidden local dependencies?

#### Practice in isolation

20 min: explain the full request path from memory before opening the architecture diagram.

#### Build

1. Use a clean directory or disposable host; clone, configure synthetic/test credentials, install from locks, migrate and start using the README
2. Re-run deterministic checks and a small real-Entra smoke where authorized; fix missing setup steps
3. Without an AI-generated patch, make one small mentor-selected change such as adding a validated response field, and explain the files/tests it touches

#### Acceptance: consider this complete when

- [ ] The clean checkout runs without copying untracked source files from the old directory
- [ ] The selected change passes relevant checks and the learner explains each changed line
- [ ] Updated instructions resolve every setup gap encountered; original persistent volumes remain untouched

#### Learning outcomes

Reproducibility, debugging from evidence and demonstrating understanding through a small independent change.

#### After-task knowledge check

1. Which local assumption caused the most trouble?
2. What would need to change to deploy a second independent instance?

#### Transfer exercise

15 min: remove a harmless generated artifact and explain how the documented build recreates it.

#### Evidence and reflection

Clean-setup record, independent-change PR and final setup corrections.

Also complete the global definition of done and `docs/learning/T55.md`.


### T56: Deliver the final demo and learning review

**Milestone:** M8  
**Time box:** 2 hours, including learning/checks  
**Depends on:** T55, T52, T49

**Change scope:** git, web, api, identity, mcp, data, cache, ops.

```mermaid
flowchart TD
  G["GitHub checks"] --> O["VPS / delivery"]
  W["React / web"] --> A["Chat API"]
  A --> M["MCP tools"]
  A --> I["Entra identity"]
  A --> D["PostgreSQL"]
  M --> D
  M --> R["Redis / providers"]
  style G fill:#d5edf0
  style W fill:#d5edf0
  style A fill:#d5edf0
  style I fill:#d5edf0
  style M fill:#d5edf0
  style D fill:#d5edf0
  style R fill:#d5edf0
  style O fill:#d5edf0
```

Show working software and explain its engineering decisions without relying on a script.

#### Previous knowledge check

1. Can you draw the three trust boundaries?
2. Can you explain one real failure and the evidence used to debug it?

#### Practice in isolation

15 min: rehearse the ten-minute demonstration in section 12 without changing implementation.

#### Build

1. Tag a reviewed v1.0.0 release with the deployed manifest, completed UAT/evaluation reports and known limitations
2. Demo ordinary chat, all three tools, private A/B isolation, MCP verified-user audit, a Redis cache hit and a failed deployment rollback
3. Complete the mentor oral review and write a one-page reflection: what you understand, what still needs practice and the next small improvement

#### Acceptance: consider this complete when

- [ ] The mentor can reproduce the core user journeys from the release instructions
- [ ] The learner explains identity/token flow, one SQL ownership filter, one Redis failure policy and the CI/CD path accurately
- [ ] All ticket reflections and evidence links exist; unresolved non-security issues are explicitly listed with a next action

#### Learning outcomes

End-to-end engineering ownership, honest limitations, technical explanation and iterative learning.

#### After-task knowledge check

1. Which part would fail first with ten times the users, and what evidence supports that prediction?
2. Which design would you now simplify and why?

#### Transfer exercise

15 min: answer one randomly selected earlier ticket question without notes, then correct any gap in the reflection.

#### Evidence and reflection

Release URL, final demo checklist and mentor review notes. A failed mandatory acceptance case keeps the release a candidate.

Also complete the global definition of done and `docs/learning/T56.md`.


## 14. Primary references and version notes

Technical references were checked on 2 December 2026. Some URLs point to current documentation and will change. Pin implementation versions at kickoff and record which protocol/model/package version you tested. The design, quotas, deadlines and acceptance targets in this handbook are project decisions, not vendor guarantees. Reference IDs in ticket pages are reading pointers.

- [S01: Microsoft: OAuth on-behalf-of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow)
- [S02: Microsoft: access-token validation](https://learn.microsoft.com/en-us/entra/identity-platform/access-tokens)
- [S03: Microsoft: secure APIs by validating claims](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation)
- [S04: Microsoft: redirect URI restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url)
- [S05: FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/)
- [S06: React: thinking in React](https://react.dev/learn/thinking-in-react)
- [S07: FastMCP: mount into FastAPI](https://gofastmcp.com/docs/integrations/fastapi)
- [S08: MCP authorization specification](https://modelcontextprotocol.io/specification/latest/basic/authorization)
- [S09: FastMCP: external token verification](https://gofastmcp.com/docs/servers/auth/token-verification)
- [S10: Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling)
- [S11: GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [S12: Docker: Compose networking](https://docs.docker.com/compose/how-tos/networking/)
- [S13: PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial.html)
- [S14: Microsoft: add app roles](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps)
- [S15: Microsoft: MSAL React getting started](https://learn.microsoft.com/en-us/entra/msal/javascript/react/getting-started)
- [S16: Microsoft: web API calling downstream APIs](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-web-api-call-api-overview)
- [S17: Ollama: embeddings](https://docs.ollama.com/capabilities/embeddings)
- [S18: Nomic: embedding model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- [S19: Open-Meteo: current weather API](https://open-meteo.com/en/docs)
- [S20: Open-Meteo: terms and attribution](https://open-meteo.com/en/terms)
- [S21: SearXNG: JSON search API](https://docs.searxng.org/dev/search_api.html)
- [S22: SearXNG: container deployment](https://docs.searxng.org/admin/installation-docker)
- [S23: pgvector: exact vector similarity search](https://github.com/pgvector/pgvector)
- [S24: OpenTelemetry: Python instrumentation](https://opentelemetry.io/docs/languages/python/)
- [S25: Redis: licensing options](https://redis.io/legal/licenses/)
- [S26: Docker: packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- [S27: OpenSSL: certificate requests and extensions](https://docs.openssl.org/master/man1/openssl-req/)
- [S28: GitHub: deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
- [S29: Qwen: Qwen3-4B model card and license](https://huggingface.co/Qwen/Qwen3-4B)
