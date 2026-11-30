# Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ EVENT : "organizes"
    USER ||--o{ REGISTRATION : "submits"
    EVENT ||--o{ REGISTRATION : "has"

    USER {
        bigint id PK
        string email UK
        string role "attendee | organizer | admin"
        string first_name
        string last_name
        string phone
    }

    EVENT {
        bigint id PK
        bigint organizer_id FK
        string title
        string slug UK
        string category
        string venue
        boolean is_online
        string online_link
        timestamptz start_at
        timestamptz end_at
        timestamptz registration_deadline
        int capacity "CHECK > 0"
        boolean is_published
    }

    REGISTRATION {
        bigint id PK
        bigint user_id FK
        bigint event_id FK
        string status "confirmed | waitlisted | cancelled"
        uuid ticket_code UK
        timestamptz registered_at
        timestamptz cancelled_at
        text notes
    }
```

## Database Integrity Rules

- `event_end_after_start`: `end_at > start_at`
- `event_deadline_on_or_before_start`: `registration_deadline <= start_at`
- `event_capacity_positive`: `capacity > 0`
- `one_active_registration_per_user_event`: partial unique index on `(user_id, event_id) WHERE status != 'cancelled'`, preventing duplicate active bookings while allowing re-registration after cancellation.
