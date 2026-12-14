# App Database Schema (`app_db`)

Versioned via Alembic (`0001_initial` -> `0002_add_title`).

![app_db Relational Schema](./app-db-schema.svg)

```mermaid
erDiagram
    conversations ||--o{ turns : "has turns"
    conversations ||--o{ messages : "has messages"
    turns ||--o{ messages : "produces"

    conversations {
        uuid id PK
        string tenant_id "owner index ix_conversations_tenant_owner"
        string owner_oid "owner index ix_conversations_tenant_owner"
        string title "nullable, added in 0002_add_title"
        datetime created_at
        datetime updated_at
    }

    turns {
        uuid id PK
        uuid conversation_id FK "-> conversations.id"
        string tenant_id "uq_turns_owner_conversation_request"
        string owner_oid "uq_turns_owner_conversation_request"
        string client_request_id "idempotency key"
        string status "running | completed | failed"
    }

    messages {
        uuid id PK
        uuid conversation_id FK "-> conversations.id"
        uuid turn_id FK "-> turns.id"
        string role
        text content
        int sequence "uq_messages_conversation_sequence"
        datetime created_at
    }
```

## Key Constraints & Roles
- **Foreign keys:** `turns.conversation_id` -> `conversations.id`; `messages.conversation_id` -> `conversations.id`; `messages.turn_id` -> `turns.id`. Invalid parent IDs are rejected by PostgreSQL.
- **Unique constraints:** `uq_turns_owner_conversation_request` prevents duplicate `client_request_id` turns; `uq_messages_conversation_sequence` enforces ordered message sequences per conversation.
- **Least privilege:** `app_migrator` owns schema/DDL (`alembic upgrade head`); `app_runtime` only gets DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) and cannot `CREATE TABLE`.
