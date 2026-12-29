# CLI Commands

Run from the project root:

```powershell
python .\src\main.py [--profile NAME] <command> [options]
```

Add `--help` to any command for its options.

## Profiles

`--profile` selects which saved login to use (default: `default`). It goes
**before** the command name. Use a different profile in each terminal to be
logged in as different users at once.

```powershell
python .\src\main.py --profile alice login
python .\src\main.py --profile alice favorite
```

Names may contain letters, digits, `_` and `-`. Without `--profile`, set
`$env:MEDIA_SESSION_FILE = "$HOME\.media-review\session_alice"` once per
terminal instead.

## Account

| Command | What it does |
|---|---|
| `signup` | Create a user (asks for username and password) |
| `login` | Start a session (valid 5 minutes after the last command) |
| `logout` | End the session of this profile |

## Media

| Command | What it does |
|---|---|
| `add-media --type movie --name "X" --genre drama` | Add one item. Type: `movie`, `song`, `show` |
| `bulk-media --file media.txt` | Add many items from a CSV |
| `list-media --type movies` | List items with average rating. Type: `movies`, `songs`, `webshows` |
| `get-all-media` | List everything |

`bulk-media` file, three columns `name,type,genre`:

```csv
"Example Movie","movie","drama"
"Example Song","song","pop"
```

## Reviews

| Command | What it does |
|---|---|
| `add-review --mid 11212 --rating 5 --comment "Great"` | Add or replace your review (rating 0-5) |
| `list-reviews --name "inception" [--k 5]` | Best reviews first; `--k` limits the count |
| `bulk-reviews --file reviews.csv [--workers 4]` | Import many reviews as the logged-in user |

`bulk-reviews` file, three columns `media_id,rating,comment` (no user column):

```csv
11212,4,"Lovely melody with an uplifting chorus."
11213,5,"Great pacing"
```

## Recommendations, favorites, notifications

| Command | What it does |
|---|---|
| `recommend [--top 10]` | Up to `--top` suggestions per media type (at least 1) |
| `favorite` | Show your favorites |
| `addfavorite --mid 11212` | Add a favorite |
| `removeFavorite --mid 11212` | Remove a favorite |
| `notification --mid 11212` | Show and clear unread reviews of a favorite |

## Sample data

Ready to use files are in `src\data`. Load the media first, because the review
files refer to its IDs (11212 and up).

| File | Rows | Use with | Note |
|---|---:|---|---|
| `media.txt` | 62 | `bulk-media` | 20 movies, 21 songs, 21 shows |
| `reviews_1.csv` | 10 | `bulk-reviews` | Small mixed sample |
| `reviews_2.csv` | 22 | `bulk-reviews` | Each media ID once |
| `reviews_3.csv` | 150 | `bulk-reviews` | 63 media IDs repeated; stress test for threads |
| `reviews.txt` | 21 | `bulk-reviews` | Only two media IDs; duplicate test |

```powershell
python .\src\main.py bulk-media --file ".\src\data\media.txt"
python .\src\main.py bulk-reviews --file ".\src\data\reviews_2.csv"
```

## Messages and exit codes

| Message | Cause |
|---|---|
| `SESSION EXPIRED OR INVALID` | Not logged in on this profile; log in again |
| `ERROR: INVALID USERNAME OR PASSWORD` | Wrong login |
| `ERROR: MEDIA ID DOES NOT EXIST: <id>` | Unknown media ID |
| `ERROR: FILE NOT FOUND: <file>` | Wrong `--file` path |
| `ERROR: CANNOT CONNECT TO REDIS...` | Redis is not running |
| `ERROR: CANNOT CONNECT TO DATABASE...` | PostgreSQL is down or `DATABASE_URL` is wrong |

Errors exit with code 1; Ctrl+C exits with 130.