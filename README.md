# CerealAPI

## Setup

Install the project dependencies:

```powershell
pip install -r requirements.txt
```

Run commands from the repository root so SQLite uses the same `./cereal.db` file.

## Database setup

Create the SQLite database and tables from the SQLAlchemy models:

```powershell
python -m app.db.init_db
```

Run this once before the first import. It is safe to run again: existing tables
are not deleted or reloaded. However, it does not migrate changes to existing
tables if the models change.

## Importing cereal data

After creating the database, import the default dataset:

```powershell
python -m app.import_data
```

To import a different CSV file, pass its path:

```powershell
python -m app.import_data path\to\new-cereals.csv
```

The importer does not create the database or tables. It requires a `.csv` file
with the same 16 column names as `data/cereal.csv`; columns can be in any order,
but missing or additional columns are rejected. It validates row values before
writing and updates existing cereals by name, so importing a file again does
not create duplicates. Missing nutrient values marked as `-1` are stored as
`NULL`.

## Running the API

Start the API after database setup and data import:

```powershell
uvicorn app.main:app --reload
```

Starting the API does not recreate the tables or reimport the CSV. The SQLite
database and imported records persist between runs.