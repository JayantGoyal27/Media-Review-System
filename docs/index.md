# Media Review System

A command-line app for rating and reviewing **movies, songs and web shows**,
with personal recommendations and notifications. Several users can use it at
the same time from different terminals.

## What it does

| You can | How |
|---|---|
| Keep a catalogue of movies, songs and shows | Add one by one or import a CSV |
| Rate and review any item (0-5) | One review at a time, or a bulk CSV import |
| See the best reviews and average ratings | Cached in Redis for fast repeat reads |
| Get recommendations | Based on the genres you rate highest |
| Follow favorites | Get notified about new reviews of them |
| Work as different users | One login per terminal with `--profile` |

## How it is built

```text
  python main.py <command>
          |
   cli.py (arguments)  ->  main.py (login check + dispatch)
          |
  +-------+---------+-----------------+----------------+
  | mediaFactory    | reviewFactory   | recommendation | notification
  +-------+---------+--------+--------+-------+--------+
          |                  |                |
     PostgreSQL         Redis (cache)    PostgreSQL
     (all data)      (sessions + reviews)
```

| Part | Technology | Used for |
|---|---|---|
| Data | PostgreSQL via `psycopg` | Users, media, reviews, favorites, notifications |
| Cache and sessions | Redis | Login sessions (5-minute timeout), cached review lists |
| Passwords | Argon2 | Hashed, never stored as plain text |
| Bulk imports | Threads (reviews) and `asyncio` (media) | Insert many rows at once |
| Language | Python 3.15 | |

## Where to go next

1. [Getting Started](getting-started.md): install, configure, first run.
2. [Features](features.md): what each part does and its limits.
3. [CLI Commands](cli-commands.md): every command with examples.