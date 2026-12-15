# Cereal Workbench

A dependency-free frontend for manually exercising the Cereal API.

## Try it

1. Start the FastAPI app using the project's existing instructions.
2. Open the app's URL in a browser (for example, `http://127.0.0.1:8000`).

The frontend sends API requests to the same origin that served the page. It must be mounted by FastAPI; opening `index.html` directly or serving it from a separate static server will not connect to the API.

Browsing and filtering cereals do not require an account. Register with a username of 2–50 characters and a password of 16–64 characters, then log in to create, edit, or delete cereals. Log out using the account controls.

Select a cereal's name to view its picture, if available, and all nutrition and serving details supplied by the API. This does not require logging in. The dataset does not contain ingredient lists.

The API uses an HTTP-only, secure session cookie, so use HTTPS (or a browser-trusted local address such as `http://127.0.0.1:8000`). The frontend stores only the username as a display hint; the API checks the cookie on every write. If a session expires or is revoked, log in again to continue editing. The API does not expose a session-status endpoint, so the displayed sign-in state cannot be verified until a write is attempted.

## API operations used

- `GET /cereals` with optional filters for name, manufacturer, type, and all numeric cereal fields; supports `eq`/`ne` for text and category fields and all comparison operators for numeric fields
- `GET /cereals/{id}` to fetch one cereal by ID
- `GET /cereals/{id}/picture` to display a cereal's picture
- A separate exact cereal-name search is available above the filter builder
- Sorting by any supported sort field in ascending or descending order
- `POST /cereals` to create or update a cereal
- `DELETE /cereals/{id}` to delete a cereal
- `POST /auth/register`, `/auth/login`, and `/auth/logout` for account access

The UI sends `cereal_type` in write requests and reads `type` from cereal responses, matching the current API schema. Changes are persisted by the API; deletion requires confirmation.
