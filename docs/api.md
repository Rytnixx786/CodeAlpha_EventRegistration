# API Reference

Interactive OpenAPI docs run at `/api/docs/` (Swagger UI) and `/api/redoc/`.

## Authentication

Obtain a JWT pair via `POST /api/auth/login/` and pass `Authorization: Bearer <access_token>` on protected endpoints.

## Error Envelope

```json
{
  "error": {
    "code": "ALREADY_REGISTERED",
    "message": "You already have an active registration for this event."
  }
}
```

## Endpoint Summary

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health/` | Public | Service and database ping |
| `POST` | `/api/auth/register/` | Public | Register `attendee` or `organizer` |
| `POST` | `/api/auth/login/` | Public | Obtain JWT access & refresh tokens |
| `POST` | `/api/auth/refresh/` | Public | Refresh access token |
| `GET/PATCH` | `/api/auth/me/` | Authenticated | View or update own profile |
| `GET` | `/api/events/` | Public | List published events (`category`, `upcoming`, `date_from`, `date_to`, `search`, `ordering`, `mine=true`) |
| `POST` | `/api/events/` | Organizer / Admin | Create event |
| `GET` | `/api/events/{id_or_slug}/` | Public | Retrieve event details (`seats_taken`, `seats_left`, `is_registration_open`) |
| `PUT/PATCH/DELETE` | `/api/events/{id_or_slug}/` | Owner Organizer / Admin | Update or delete event (blocks shrinking capacity below confirmed count) |
| `POST` | `/api/events/{id_or_slug}/register/` | Authenticated | Register for event (`confirmed` or `waitlisted`, returns `ticket_code`) |
| `GET` | `/api/events/{id_or_slug}/registrations/` | Owner Organizer / Admin | Attendee list (`?status=`, `?format=csv` export) |
| `GET` | `/api/registrations/me/` | Authenticated | Current user's registrations (`?status=`, `?upcoming=true`) |
| `GET` | `/api/registrations/{id}/` | Owner | Retrieve single registration |
| `POST` | `/api/registrations/{id}/cancel/` | Owner | Cancel registration & promote earliest waitlisted attendee |
