# Media Review System CLI commands

Run commands from the repository root in PowerShell:

```powershell
python .\src\main.py <command> [options]
```

Use `python .\src\main.py --help` to list commands and
`python .\src\main.py <command> --help` for a command's options.

## Account and session

```powershell
python .\src\main.py signup
python .\src\main.py login
python .\src\main.py logout
```

`signup` and `login` prompt for credentials. Log in before using the protected
media, review, recommendation, favorite, or notification commands. Sessions
expire after the configured 300-second inactivity period; run `login` again
when prompted.

## Media

```powershell
python .\src\main.py add-media --type movie --name "Example Movie" --genre drama
python .\src\main.py bulk-media --file ".\media.csv"
python .\src\main.py list-media --type movies
python .\src\main.py list-media --type songs
python .\src\main.py list-media --type webshows
python .\src\main.py get-all-media
```

Valid `add-media --type` values are `movie`, `song`, and `show`. For
`list-media --type`, use `movies`, `songs`, or `webshows`.

The bulk media file is CSV with three columns per row: `name,type,genre`.
For example:

```csv
"Example Movie","movie","drama"
"Example Song","song","pop"
```

## Reviews

```powershell
python .\src\main.py add-review --mid 12 --rating 5 --comment "Great"
python .\src\main.py list-reviews --name "Example Movie"
python .\src\main.py list-reviews --name "Example Movie" --k 5
python .\src\main.py bulk-reviews --file ".\reviews.csv"
python .\src\main.py bulk-reviews --file ".\src\data\reviews_3.csv" --workers 4
```

Ratings must be from 0 to 5. The bulk reviews file is CSV with three columns:
`media_id,rating,comment`.

## Recommendations, favorites, and notifications

```powershell
python .\src\main.py recommend
python .\src\main.py recommend --top 5
python .\src\main.py favorite
python .\src\main.py addfavorite --mid 12
python .\src\main.py removeFavorite --mid 12
python .\src\main.py notification --mid 12
```

`--top` is the maximum number of recommendations **per media type**, so the
command can return up to three times that number across movies, songs, and
shows. `notification --mid` shows unread review notifications for a favorited
media item.

## Logging

Application logs are written to `LOGS.log` in the current working directory.
The file is appended to across runs; errors are also printed to the console.

# Terminal 1
$env:MEDIA_SESSION_FILE = "$HOME\.media-review\session_jayant"
python .\src\main.py login
python .\src\main.py favorite

# Terminal 2
$env:MEDIA_SESSION_FILE = "$HOME\.media-review\session_arpit"
python .\src\main.py login
python .\src\main.py recommend