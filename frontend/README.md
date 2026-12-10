# Cereal Workbench

A dependency-free frontend for manually exercising the Cereal API.

## Try it

1. Start the FastAPI app using the project's existing instructions.
2. Open the app's URL in a browser (for example, `http://127.0.0.1:8000`).

The frontend sends API requests to the same origin that served the page. It must be mounted by FastAPI; opening `index.html` directly or serving it from a separate static server will not connect to the API.

## API operations used

- `GET /cereals` with optional filters for name, manufacturer, type, and all numeric cereal fields; supports `eq`/`ne` for text and category fields and all comparison operators for numeric fields
- `GET /cereals/{id}` to fetch one cereal by ID
- A separate exact cereal-name search is available above the filter builder
- Sorting by any supported sort field in ascending or descending order
- `POST /cereals` to create or update a cereal
- `DELETE /cereals/{id}` to delete a cereal

The UI sends `cereal_type` in write requests and reads `type` from cereal responses, matching the current API schema. Changes are persisted by the API; deletion requires confirmation.
