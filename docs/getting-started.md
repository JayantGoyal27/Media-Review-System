# Getting Started

## Requirements

- Python 3.15 and [uv](https://docs.astral.sh/uv/)
- PostgreSQL running on your machine
- Redis running on `localhost:6379`

## 1. Install

```powershell
git clone https://github.com/JayantGoyal27/Media-Review-System.git
cd Media-Review-System
uv sync
```

## 2. Configure the database

Create an empty PostgreSQL database named `media_review`, then add a `.env`
file in the project root (it is git-ignored, never commit it):

```text
DATABASE_URL=postgresql://<user>:<password>@localhost:5432/media_review
```

If the password has special characters (`@`, `/`, `#`), URL-encode them
(`@` becomes `%40`).

## 3. Create the tables

Run this once in `psql`:

```sql
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE media (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  type TEXT NOT NULL CHECK (type IN ('movie', 'song', 'show')),
  genre TEXT,
  UNIQUE (name, type)
);

CREATE TABLE reviews (
  id SERIAL PRIMARY KEY,
  userid INT NOT NULL REFERENCES users(id),
  mediaid INT NOT NULL REFERENCES media(id),
  ratings INT NOT NULL CHECK (ratings BETWEEN 0 AND 5),
  comments TEXT,
  UNIQUE (userid, mediaid)
);

CREATE TABLE favorite (
  id SERIAL PRIMARY KEY,
  userid INT NOT NULL REFERENCES users(id),
  mediaid INT NOT NULL REFERENCES media(id)
);

CREATE TABLE notifications (
  id BIGSERIAL PRIMARY KEY,
  review_id BIGINT NOT NULL,
  mediaid INT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE notification_reads (
  userid INT NOT NULL REFERENCES users(id),
  notification_id BIGINT NOT NULL REFERENCES notifications(id),
  read_at TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (userid, notification_id)
);

-- One view per media type, with the average rating
CREATE VIEW movies AS
  SELECT m.id, m.name, round(avg(r.ratings), 2) AS rating, m.genre
  FROM media m LEFT JOIN reviews r ON m.id = r.mediaid
  WHERE m.type = 'movie' GROUP BY m.id, m.name, m.genre;
-- Create "songs" (type 'song') and "webshows" (type 'show') the same way.

-- Every new review creates a notification
CREATE FUNCTION notify_new_review() RETURNS trigger AS $$
BEGIN
  INSERT INTO notifications (review_id, mediaid) VALUES (NEW.id, NEW.mediaid);
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER review_insert_trigger AFTER INSERT ON reviews
  FOR EACH ROW EXECUTE FUNCTION notify_new_review();
```

!!! note
    This schema is rebuilt from the running database. The
    `UNIQUE (userid, mediaid)` on `reviews` is recommended: it stops one user
    from reviewing the same item twice. Add it only after removing existing
    duplicates.

## 4. First run

```powershell
python .\src\main.py signup
python .\src\main.py login
python .\src\main.py bulk-media --file ".\src\data\media.txt"
python .\src\main.py get-all-media
python .\src\main.py add-review --mid 11212 --rating 5 --comment "Great"
python .\src\main.py recommend --top 3
```

Use the IDs printed by `get-all-media` for `--mid`.

## Two users at once

Give every terminal its own profile:

```powershell
python .\src\main.py --profile alice login      # terminal 1
python .\src\main.py --profile bob login        # terminal 2
```

See [CLI Commands](cli-commands.md#profiles) for details.

## Run the tests

```powershell
python -m pytest tests
```

The tests use fake databases, so PostgreSQL and Redis are not needed.

## Read these docs locally

```powershell
mkdocs serve
```

Then open <http://127.0.0.1:8000>.