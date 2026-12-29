# Media Review System CLI commands

Run commands from the repository root in PowerShell:

```powershell
python .\src\main.py [--profile NAME] <command> [options]
```

Use `python .\src\main.py --help` to list commands and
`python .\src\main.py <command> --help` for a command's options.

## Before you start

- PostgreSQL and Redis must be running.
- Create a `.env` file in the repository root with your database URL
  (the file is not committed to git):

  ```text
  DATABASE_URL=postgresql://postgres:<password>@localhost:5432/media_review
  ```

- Install dependencies with `uv sync`.

## Account and session

```powershell
python .\src\main.py signup
python .\src\main.py login
python .\src\main.py logout
```

`signup` and `login` prompt for a username and password. Passwords are stored
as Argon2 hashes. Log in before using the media, review, recommendation,
favorite, or notification commands.

A session expires after 300 seconds without any command. Every command resets
the timer. When it expires, run `login` again.

### Several users at once (`--profile`)

Each terminal can be logged in as a different user by giving it its own
profile name. `--profile` goes **before** the command name. Without it, the
profile is `default`.

```powershell
# Terminal 1
python .\src\main.py --profile jayant login
python .\src\main.py --profile jayant add-review --mid 11212 --rating 5

# Terminal 2
python .\src\main.py --profile arpit login
python .\src\main.py --profile arpit recommend
```

- The profile name is only a label for the saved login. It does not have to
  match the username.
- Allowed characters are letters, digits, `_` and `-`.
- `logout` only ends the session of that profile.
- Logging in again on the same profile replaces its previous session.
- To avoid typing `--profile` every time, set the session file once per
  terminal: `$env:MEDIA_SESSION_FILE = "$HOME\.media-review\session_jayant"`.

## Media

```powershell
python .\src\main.py add-media --type movie --name "Example Movie" --genre drama
python .\src\main.py bulk-media --file ".\src\data\media.txt"
python .\src\main.py list-media --type movies
python .\src\main.py list-media --type songs
python .\src\main.py list-media --type webshows
python .\src\main.py get-all-media
```

Valid `add-media --type` values are `movie`, `song`, and `show`. For
`list-media --type`, use `movies`, `songs`, or `webshows`.

Names, types and genres are stored in lower case. A media item that already
exists (same name and type) is reported as `MEDIA ALREADY EXISTS` and is not
added again.

The bulk media file is CSV with three columns per row: `name,type,genre`.
For example:

```csv
"Example Movie","movie","drama"
"Example Song","song","pop"
```

`bulk-media` inserts all rows at the same time. A row that does not have three
columns is skipped, and a row that fails to insert (for example an unknown
type) does not stop the others. At the end it prints
`BULK MEDIA DONE: <n> OK, <n> FAILED`.

## Reviews

```powershell
python .\src\main.py add-review --mid 11212 --rating 5 --comment "Great"
python .\src\main.py list-reviews --name "Example Movie"
python .\src\main.py list-reviews --name "Example Movie" --k 5
python .\src\main.py bulk-reviews --file ".\src\data\reviews_2.csv"
python .\src\main.py bulk-reviews --file ".\src\data\reviews_3.csv" --workers 4
```

- Ratings must be whole numbers from 0 to 5.
- Reviewing the same media again replaces your earlier review.
- `list-reviews` shows the highest rated reviews first. `--k` limits how many
  are shown. Without `--k`, all are shown.
- Results are cached in Redis for a few minutes and the cache is cleared when
  a review for that media changes. The first line printed tells you whether
  the result came from the cache (`CACHE HIT`) or the database (`CACHE MISS`).
  If Redis is down, reviews are still read from the database.

The bulk reviews file is CSV with three columns: `media_id,rating,comment`.
There is no user column: every row is saved for the user who is logged in.

```csv
11212,4,"Lovely melody with an uplifting chorus."
11213,5,"Great pacing"
```

`bulk-reviews` splits the rows between `--workers` threads (default 4), each
with its own database connection. Rows with a wrong format, a rating outside
0–5, or a media ID that does not exist are skipped and written to the log. The
final message reports how many reviews were saved.

> **Duplicate media IDs:** if the same `media_id` appears many times in one
> file (as in `reviews_3.csv`), threads can block each other and PostgreSQL may
> stop one with a `deadlock detected` error. Use fewer workers (`--workers 1`)
> for files like that.

## Recommendations, favorites, and notifications

```powershell
python .\src\main.py recommend
python .\src\main.py recommend --top 5
python .\src\main.py favorite
python .\src\main.py addfavorite --mid 11212
python .\src\main.py removeFavorite --mid 11212
python .\src\main.py notification --mid 11212
```

`--top` is the maximum number of recommendations **per media type**, so the
command can return up to three times that number across movies, songs, and
shows. It must be 1 or more. Media you have already reviewed is not
recommended.

`addfavorite` fails with `MEDIA ID DOES NOT EXIST` for an unknown ID.
`notification --mid` shows unread review notifications for a favorited media
item and marks them as read.

## Sample data (`src\data`)

| File | Rows | Use with | Notes |
|---|---:|---|---|
| `media.txt` | 62 | `bulk-media` | 20 movies, 21 songs, 21 shows. Works as is. |
| `reviews_2.csv` | 22 | `bulk-reviews` | Correct format. Every media ID appears once. |
| `reviews_3.csv` | 150 | `bulk-reviews` | Correct format, but only 63 different media IDs (87 repeats). Use it to test the threads. See the duplicate IDs note above. |
| `reviews_1.csv` | 10 | `bulk-reviews` | Small mixed sample (songs, movies, shows). Every media ID appears once. |
| `reviews.txt` | 21 | `bulk-reviews` | Only two media IDs (11213 and 11214) repeated many times. Use it to test duplicate handling and `--workers 1`. |

All review files use the three-column format and real media IDs (11212 and
up). Those IDs have to exist in your database, so load `media.txt` first, or
adjust the IDs if your database has different ones.

Suggested order for a fresh test:

```powershell
python .\src\main.py signup
python .\src\main.py login
python .\src\main.py bulk-media --file ".\src\data\media.txt"
python .\src\main.py get-all-media
python .\src\main.py bulk-reviews --file ".\src\data\reviews_2.csv"
python .\src\main.py recommend --top 3
```

## Errors and exit codes

Expected problems print one line and exit with code 1:

| Message | Cause |
|---|---|
| `SESSION EXPIRED OR INVALID` / `PLEASE LOGIN FIRST` | Not logged in on this profile (the command does nothing) |
| `ERROR: INVALID USERNAME OR PASSWORD` | Wrong login |
| `ERROR: PLEASE CHOOSE A DIFFERENT USERNAME \| ALREADY TAKEN` | Username exists |
| `ERROR: MEDIA ID DOES NOT EXIST: <id>` | Unknown media ID (`add-review`, `addfavorite`) |
| `ERROR: FILE NOT FOUND: <file>` | Bad `--file` path |
| `ERROR: --top must be a positive integer` | `--top` below 1 |
| `ERROR: CANNOT CONNECT TO REDIS. IS IT RUNNING?` | Redis is down |
| `DATABASE ERROR: ...` | PostgreSQL rejected the query |
| `ERROR: CANNOT CONNECT TO DATABASE: ...` | Wrong `DATABASE_URL` or PostgreSQL is down |

Ctrl+C prints `CANCELLED` and exits with code 130. Anything unexpected prints
`UNEXPECTED ERROR. SEE LOGS.log FOR DETAILS`.

## Logging

Application logs are written to `LOGS.log` in the current working directory.
The file is appended to across runs. Errors are also printed to the console.

## Tests

```powershell
python -m pytest tests
```

The tests use fake databases, so PostgreSQL and Redis are not needed. See
`report\test2.md` for the latest results.
