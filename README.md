# CerealAPI

CerealAPI is a FastAPI application and browser workbench for browsing and managing a cereal catalog. It includes:

- A SQLite database backed by SQLAlchemy.
- A CSV importer with validation and name-based upsert behavior.
- Cereal filtering, sorting, detail, and picture endpoints.
- Registration and login with HTTP-only session cookies.
- A dependency-free frontend for catalog browsing and account-based editing.
- Interactive API documentation at `/docs`.

## Requirements

- Python 3.10 or newer
- PowerShell

The project dependencies are listed in `requirements.txt`.

## Setup

Run all commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create the SQLite tables:

```powershell
python -m app.db.init_db
```

This creates `cereal.db` and all application tables when they do not already exist. It does not delete existing data or migrate existing table schemas.

Import the bundled cereal dataset:

```powershell
python -m app.import_data
```

The default source is `data/cereal.csv`. To import another file:

```powershell
python -m app.import_data path\to\new-cereals.csv
```

The importer requires the 16 column names from the bundled CSV, accepts them in any order, validates manufacturer, cereal type, shelf, vitamin, integer, float, and nullable nutrient values, and updates an existing cereal by name. It does not create duplicate cereal names. CSV nutrient values of `-1` are stored as `NULL`.

## Run the application

```powershell
uvicorn app.main:app --reload
```

Open:

- Workbench: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/health

Starting the API does not recreate tables or reimport the CSV. SQLite data persists in `cereal.db`.

## Frontend

The workbench is served by FastAPI from `frontend/` and uses the same origin for API requests. It supports:

- Browsing all cereal records.
- Fetching a cereal by ID or exact name.
- Combining filters and sorting results.
- Viewing nutrition, serving, catalog, and available picture details.
- Registering and logging in.
- Creating, editing, and deleting cereals while authenticated.

Open the app through FastAPI rather than opening `frontend/index.html` directly. For more frontend details, see [frontend/README.md](frontend/README.md).

## Authentication

Registration and login use the `/auth` endpoints:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/auth/register` | Create a user |
| `POST` | `/auth/login` | Start a 24-hour session |
| `POST` | `/auth/logout` | Revoke the current session |

Registration requirements:

- Username: 2–50 characters
- Password: 16–64 characters
- Usernames must be unique

Login creates an HTTP-only, secure, same-site `session` cookie. The cookie is checked for every cereal write. Use HTTPS in deployed environments; `127.0.0.1` is treated as a browser-trusted local address for local development.

Reading cereals and cereal pictures does not require authentication. Creating or updating cereals with `POST /cereals` and deleting them with `DELETE /cereals/{id}` require a valid session.

## Cereal API

### List and filter cereals

```text
GET /cereals
```

No query parameters returns all cereals. Filters use the field name and an optional operator:

```text
?name=Cheerios
?name__contains=Cheer
?calories__gte=100
?calories__lt=150
?mfr__eq=G
?type__eq=C
```

Supported fields:

`name`, `mfr`, `type`, `calories`, `protein`, `fat`, `sodium`, `fiber`, `carbo`, `sugars`, `potass`, `vitamins`, `shelf`, `weight`, `cups`, `rating`

Text and category operators:

- `eq`
- `ne`
- `contains` for `name` only

Numeric operators:

- `eq`
- `ne`
- `gt`
- `gte`
- `lt`
- `lte`

When no operator is supplied, `eq` is used.

Sort with:

```text
?sort_by=rating&sort_direction=desc
```

`sort_by` accepts every cereal field, including `id`. `sort_direction` accepts `asc` or `desc`; the default is `asc`.

Manufacturer codes are `A`, `G`, `K`, `N`, `P`, `Q`, and `R`. Cereal types are `C` (cold) and `H` (hot).

### Get or update one cereal

| Method | Endpoint | Authentication | Purpose |
| --- | --- | --- | --- |
| `GET` | `/cereals/{id}` | No | Get a cereal |
| `GET` | `/cereals/{id}/picture` | No | Get an available cereal picture |
| `POST` | `/cereals` | Yes | Create or update a cereal |
| `DELETE` | `/cereals/{id}` | Yes | Delete a cereal |

`POST /cereals` creates a cereal when `id` is omitted or `null`. It updates the existing cereal when `id` is supplied. The request body uses `type` for cereal type:

```json
{
  "name": "Example Cereal",
  "mfr": "G",
  "type": "C",
  "calories": 110,
  "protein": 2,
  "fat": 1,
  "sodium": 180,
  "fiber": 2,
  "carbo": 22,
  "sugars": 8,
  "potass": 100,
  "vitamins": 25,
  "shelf": 2,
  "weight": 1,
  "cups": 1,
  "rating": 50
}
```

Response cereal objects use the same `type` field. Cereal writes accept:

- Manufacturer: `A`, `G`, `K`, `N`, `P`, `Q`, or `R`
- Cereal type: `C` or `H`
- Shelf: `1`, `2`, or `3`
- Vitamins: `0`, `25`, `50`, or `100`
- Nullable numeric fields: `fiber`, `carbo`, `sugars`, and `potass`

## Pictures

Pictures are stored in `data/Cereal Pictures/`. The picture route matches the cereal name against a picture filename after removing whitespace and ignoring case. Supported extensions are `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, and `.bmp`.

If a cereal or matching picture is unavailable, `GET /cereals/{id}/picture` returns `404`.

## Tests

Run the test suite from the repository root:

```powershell
pytest -q
```

The tests cover API validation, authentication, cereal CRUD operations, filters, CSV import behavior, and picture lookup.

## Project layout

```text
app/
  api/routes/       FastAPI cereal and authentication routes
  db/               SQLAlchemy engine and table initialization
  models/           Cereal, user, and session models
  schemas/          Pydantic request and response models
  services/         Database and session operations
  import_data.py    CSV validation and import command
  main.py           Application setup and frontend mounting
frontend/
  index.html        Workbench markup
  app.js            Frontend API operations
  styles.css        Workbench styles
data/
  cereal.csv        Default cereal dataset
  Cereal Pictures/  Optional cereal images
tests/
  ...               pytest test suite
```
