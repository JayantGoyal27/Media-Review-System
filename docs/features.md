# Features

## Accounts and sessions

- `signup` creates a user. Passwords are hashed with **Argon2**. Older plain-text
  passwords are upgraded automatically the first time that user logs in.
- `login` creates a session in Redis that lasts **5 minutes** after the last
  command. Every command renews it.
- Every terminal can hold its own login, so different users can work at the
  same time (see [profiles](cli-commands.md#profiles)).
- Logging out only ends the session of that profile.

## Media

- Three types: `movie`, `song`, `show`. Name and type together are unique.
- Add one item, or import a CSV file. A bulk import inserts all rows at the
  same time; a bad row is skipped or counted as failed without stopping the rest.
- Listing shows the average rating of each item (`None` if nobody rated it yet).

## Reviews

- Rating is a whole number from **0 to 5**, with an optional comment.
- Reviewing the same item again **replaces** your earlier review.
- `list-reviews` shows the best rated first. Results are cached in Redis for
  3-4 minutes and the cache is cleared when a review for that media changes.
  If Redis is down, reviews are still read from PostgreSQL.
- `bulk-reviews` imports a CSV for the logged-in user using several worker
  threads. Rows with a bad format, a rating outside 0-5 or an unknown media ID
  are skipped and logged.

## Recommendations

`recommend` returns up to `--top` items **per media type**:

1. Your favorite genres come first (the average of the ratings you gave).
2. Then items with the best average rating, then the most reviews.
3. Items you have already reviewed are left out.

## Favorites and notifications

- `addfavorite` / `removeFavorite` / `favorite` manage your list.
- Every new review creates a notification. `notification --mid <id>` shows the
  unread ones for a media item you favorited, then marks them as read.

## How work is done in parallel

| Feature | Method | Why |
|---|---|---|
| `bulk-reviews` | Worker threads, one database connection each | Each thread waits on the database, so threads overlap |
| `bulk-media` | `asyncio` with a connection pool | Many small inserts at once |
| Everything else | Plain sequential code | One query at a time, nothing to overlap |

## Errors and logs

- Expected problems (wrong password, unknown media ID, missing file, Redis or
  database down) print one clear line and exit with code 1.
- Details and tracebacks go to `LOGS.log` in the folder you run from. It is
  appended to on every run.

## Known limits

- **Repeated media IDs in one review CSV** can make PostgreSQL stop a thread
  with `deadlock detected`. Run such files with `--workers 1`.
- Session tokens are stored in files under `~/.media-review`, so anyone using
  your Windows account can use your login.
- A CSV saved with a UTF-8 BOM (some Excel exports) loses its first row.