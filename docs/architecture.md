# Architecture

Diagrams are written in [Mermaid](https://mermaid.js.org/) and render on GitHub
and in the VS Code Markdown preview.

## Project layout

```text
Media-Review-System/
├── main.py                      entry point: python main.py <command>
├── src/
│   ├── customlogging.py         shared logger (LOGS.log + console)
│   ├── data/                    sample media / review files
│   ├── db/
│   │   ├── db.py                PostgreSQL connection + async pool
│   │   ├── redis_cache.py       Redis client + cache invalidation
│   │   └── schema.sql           tables, views, trigger
│   ├── auth/
│   │   ├── auth.py              login / signup / logout / sessions
│   │   └── user.py              user model, Argon2 password hashing
│   ├── mediafactory/
│   │   └── mediaFactory.py      media catalogue + favorites
│   ├── reviewfactory/
│   │   ├── reviewFactory.py     add / bulk / list reviews (cached)
│   │   ├── review_insertion.py  insert-or-update a single review
│   │   └── threading_reviews.py threaded bulk review import
│   └── services/
│       ├── cli.py               argparse command definitions
│       ├── recommendation.py    genre-based recommendations
│       └── notification.py      new-review notifications
└── tests/
```

Modules import each other by full package path, for example
`from src.db.db import connection`, so commands must be run from the project
root.

## System architecture

```mermaid
flowchart TB
    user([User terminal<br/>python main.py --profile X command])

    subgraph app[Python CLI application - main.py + src/ packages]
        cli[cli.py<br/>argparse subcommands]
        main[main.py<br/>session check + command dispatch<br/>top-level error handling]

        subgraph authLayer[Authentication]
            auth[auth.py<br/>login / signup / logout<br/>validate_session]
            usr[user.py<br/>user class<br/>Argon2 hashing]
        end

        subgraph domain[Domain services]
            mf[mediaFactory.py<br/>MediaFactory<br/>media + favorites]
            rf[reviewFactory.py<br/>reviewFactory<br/>add / bulk / fetch reviews]
            rec[recommendation.py<br/>genre-based recommendations]
            notif[notification.py<br/>unread review notifications]
        end

        subgraph workers[Bulk import engines]
            asyncio[asyncio.gather<br/>bulk-media]
            threads[threading_reviews.py<br/>ThreadPoolExecutor<br/>bulk-reviews]
            ins[review_insertion.py<br/>insert_review upsert]
        end

        subgraph infra[Infrastructure]
            db[db.py<br/>sync connection +<br/>AsyncConnectionPool 1-10]
            rc[redis_cache.py<br/>redis_client +<br/>cache invalidation]
            log[customlogging.py<br/>logger]
        end
    end

    sessionFile[(~/.media-review/<br/>session_profile<br/>token file)]
    csv[(CSV files<br/>src/data/)]
    pg[(PostgreSQL<br/>users, media, reviews,<br/>favorite, notifications)]
    redis[(Redis :6379<br/>session:token<br/>reviews:name:k)]
    logfile[(LOGS.log)]
    env[(.env<br/>DATABASE_URL)]

    user --> cli --> main
    main --> auth
    main --> mf & rf & rec & notif
    auth --> usr
    auth <--> sessionFile
    auth --> rc

    mf --> asyncio
    rf --> threads --> ins
    rf --> ins
    rf --> rc
    csv --> asyncio
    csv --> threads

    usr & mf & rf & rec & notif --> db
    asyncio --> db
    threads -- one connection per thread --> pg
    db --> pg
    env --> db
    rc --> redis
    log --> logfile
```

## Python modules: imports

Each arrow means "imports from"; the label lists the imported names. Every
module except `cli.py` also imports `logger` from `customlogging.py` (not drawn
to keep the graph readable).

```mermaid
flowchart TB
    main[main.py<br/>project root]

    subgraph services_pkg[src/services]
        cli[cli.py]
        rec[recommendation.py]
        notif[notification.py]
    end

    subgraph auth_pkg[src/auth]
        auth[auth.py]
        user[user.py]
    end

    subgraph media_pkg[src/mediafactory]
        mf[mediaFactory.py]
    end

    subgraph review_pkg[src/reviewfactory]
        rf[reviewFactory.py]
        tr[threading_reviews.py]
        ri[review_insertion.py]
    end

    subgraph db_pkg[src/db]
        db[db.py]
        rc[redis_cache.py]
    end

    log[src/customlogging.py]

    subgraph ext[Third-party packages]
        argparse{{argparse}}
        psycopg{{psycopg / psycopg_pool}}
        redispkg{{redis}}
        argon2{{argon2}}
        dotenv{{python-dotenv}}
        stdlib{{asyncio / threading / csv}}
    end

    main -- parse_args --> cli
    main -- login, signup, logout, validate_session --> auth
    main -- MediaFactory --> mf
    main -- reviewFactory --> rf
    main -- show_recommendations --> rec
    main -- fetchNotification --> notif
    main -- pool --> db

    auth -- user --> user
    auth -- redis_client --> rc
    user -- connection --> db

    mf -- pool, connection --> db
    rf -- connection --> db
    rf -- redis_client, CACHE_TTL, invalidate_reviews_cache --> rc
    rf -- submit_reviews_threaded --> tr
    rf -- insert_review --> ri
    rec -- connection --> db
    notif -- connection --> db

    tr -- insert_review --> ri
    tr -- DATABASE_URL --> db

    cli --> argparse
    db --> psycopg
    db --> dotenv
    tr --> psycopg
    rc --> redispkg
    user --> argon2
    main --> stdlib
    mf --> stdlib
    tr --> stdlib
    db --> log
    rc --> log
```

### What runs at import time

| Module | Side effect when imported |
|---|---|
| `customlogging.py` | Creates logger `media_review`; INFO+ to `LOGS.log`, ERROR+ to the console |
| `db.py` | Loads `.env`, exits if `DATABASE_URL` is missing, opens the shared sync connection (autocommit), creates the async pool (closed until `bulk-media`) |
| `redis_cache.py` | Creates `redis_client` for `localhost:6379` (connects lazily on first command) |
| `user.py` | Creates the Argon2 `PasswordHasher` |

Because `main.py` imports `db.py`, the database must be reachable even for
`login` and `logout`.

## Python modules: classes and functions

```mermaid
classDiagram
    direction LR

    class cli_py["cli.py"] {
        +create_parser() ArgumentParser
        +parse_args() Namespace
    }

    class main_py["main.py"] {
        +main()
        +async run_bulk_media(file)
        +create_event_loop() SelectorEventLoop
    }

    class auth_py["auth.py"] {
        SESSION_TTL = 300
        +login(profile)
        +signup()
        +logout(profile)
        +validate_session(profile) int
        -session_key(token)
        -get_session_file(profile) Path
        -save_session_token(token, profile)
        -read_session_token(profile)
        -remove_session_token(profile)
    }

    class user {
        -_username
        -_password
        -_id
        +addUser() int
        +checkValidity() bool
        +fetchReview() list
        +deleteUser() bool
    }

    class MediaFactory {
        <<static>>
        +createMedia(name, type, genre)
        +async bulkMediaCreation(file)
        +deleteMedia(name, type, genre)
        +lists()
        +medialist(type)
        +favorite(userid)
        +addfavorite(userid, mid)
        +removefavorite(userid, mid)
    }

    class mediaFactory_funcs["mediaFactory.py functions"] {
        +setMedia()
        +async setMediaAsync()
        +reportMediaResult()
        +fetchmedia(type, mediaid)
        +setFavorite()
        +deleteFavorite()
        +listFavorite()
        +deleteMedia()
    }

    class reviewFactory {
        <<static>>
        +addReview(uid, mid, rating, comments)
        +bulk_review(file, user_id, workers)
        +fetch_reviews(media, k)
    }

    class threading_reviews_py["threading_reviews.py"] {
        +submit_reviews_threaded(file, userid, workers)
        +read_reviews(file, userid) list
        +create_batches(reviews, workers) list
        +process_review_batch(reviews) tuple
    }

    class review_insertion_py["review_insertion.py"] {
        +insert_review(conn, uid, mid, rating, comments) str
    }

    class recommendation_py["recommendation.py"] {
        +show_recommendations(userid, k)
        +recommend_by_genre(userid, k) list
    }

    class notification_py["notification.py"] {
        +fetchNotification(userid, mediaid)
        +get_notifications(userid, mediaid) list
        +mark_as_read(userid, ids)
    }

    class db_py["db.py"] {
        DATABASE_URL
        connection
        pool
    }

    class redis_cache_py["redis_cache.py"] {
        redis_client
        CACHE_TTL = 180
        CACHE_TTL_JITTER = 60
        +invalidate_reviews_cache(media_name)
    }

    main_py ..> cli_py
    main_py ..> auth_py
    main_py ..> MediaFactory
    main_py ..> reviewFactory
    main_py ..> recommendation_py
    main_py ..> notification_py
    auth_py ..> user
    auth_py ..> redis_cache_py
    MediaFactory ..> mediaFactory_funcs : delegates
    mediaFactory_funcs ..> db_py
    reviewFactory ..> review_insertion_py
    reviewFactory ..> threading_reviews_py
    reviewFactory ..> redis_cache_py
    reviewFactory ..> db_py
    threading_reviews_py ..> review_insertion_py
    user ..> db_py
    recommendation_py ..> db_py
    notification_py ..> db_py
```

## Python modules: command to function call chain

```mermaid
flowchart LR
    main[main.main]

    main -->|login| A1[auth.login] --> A2[user.checkValidity] --> PG1[(users)]
    A1 --> R1[(Redis SET session)]
    main -->|signup| A3[auth.signup] --> A4[user.addUser] --> PG1
    main -->|logout| A5[auth.logout] --> R2[(Redis DEL session)]

    main -->|every other command| V[auth.validate_session] --> R3[(Redis GETEX session)]

    main -->|add-media| M1[MediaFactory.createMedia] --> M2[setMedia] --> PGm[(media)]
    main -->|bulk-media| M3[run_bulk_media] --> M4[MediaFactory.bulkMediaCreation] --> M5[setMediaAsync x N<br/>asyncio.gather] --> PGm
    main -->|list-media / get-all-media| M6[MediaFactory.medialist / lists] --> M7[fetchmedia] --> PGv[(views movies / songs / webshows)]
    main -->|favorite| F1[MediaFactory.favorite] --> F2[listFavorite] --> M7
    main -->|addfavorite| F3[MediaFactory.addfavorite] --> F4[setFavorite] --> PGf[(favorite)]
    main -->|removeFavorite| F5[MediaFactory.removefavorite] --> F6[deleteFavorite] --> PGf

    main -->|add-review| RV1[reviewFactory.addReview] --> RI[insert_review] --> PGr[(reviews)]
    RV1 --> INV[invalidate_reviews_cache] --> R4[(Redis SCAN + DEL)]
    main -->|bulk-reviews| RV2[reviewFactory.bulk_review] --> T1[submit_reviews_threaded] --> T2[read_reviews + create_batches] --> T3[process_review_batch<br/>per thread] --> RI
    RV2 --> INV
    main -->|list-reviews| RV3[reviewFactory.fetch_reviews] --> R5[(Redis GET / SET)]
    RV3 -->|cache miss| PGr

    main -->|recommend| RC1[show_recommendations] --> RC2[recommend_by_genre] --> PGr
    main -->|notification| N1[fetchNotification] --> N2[get_notifications] --> PGn[(notifications)]
    N1 --> N3[mark_as_read] --> PGnr[(notification_reads)]
```

## Request flow: authenticated command

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as cli.py
    participant M as main.py
    participant A as auth.py
    participant F as session file
    participant R as Redis
    participant S as Service module
    participant P as PostgreSQL

    U->>CLI: python main.py --profile p command args
    CLI->>M: parsed args
    M->>A: validate_session(profile)
    A->>F: read token
    A->>R: GETEX session:token (renew TTL 300s)
    alt session missing or expired
        R-->>A: nil
        A-->>M: None
        M-->>U: SESSION EXPIRED OR INVALID
    else valid
        R-->>A: user_id
        A-->>M: user_id
        M->>S: dispatch(command, user_id)
        S->>P: SQL query
        P-->>S: rows
        S-->>U: printed output
    end
```

## Request flow: reviews with Redis cache

```mermaid
sequenceDiagram
    participant RF as reviewFactory
    participant R as Redis
    participant P as PostgreSQL

    Note over RF: list-reviews --name X --k N
    RF->>R: GET reviews:x:N
    alt cache hit
        R-->>RF: JSON rows
    else cache miss
        RF->>P: SELECT reviews JOIN media WHERE name = x LIMIT N
        P-->>RF: rows
        RF->>R: SET reviews:x:N (TTL 180-240s)
    end

    Note over RF: add-review / bulk-reviews
    RF->>P: insert_review (UPDATE if exists, else INSERT)
    P->>P: trigger review_insert_trigger<br/>inserts into notifications
    RF->>R: SCAN reviews:x:* then DEL keys
```

## Database schema (ER diagram)

```mermaid
erDiagram
    users {
        integer id PK "identity"
        text username UK "NOT NULL"
        text password "Argon2 hash, length >= 6"
        timestamptz created_at "default now()"
    }

    media {
        integer id PK "identity"
        text name "NOT NULL"
        text type "movie | song | show"
        text genre "NOT NULL"
    }

    reviews {
        integer id PK "identity"
        integer userid FK "NOT NULL, indexed"
        integer mediaid FK "NOT NULL, indexed"
        integer ratings "0 to 5"
        text comments
    }

    favorite {
        integer id PK "identity"
        integer userid FK
        integer mediaid FK
    }

    notifications {
        bigint id PK "identity"
        bigint review_id "logical ref to reviews.id"
        integer mediaid "logical ref to media.id"
        timestamptz created_at "default now()"
    }

    notification_reads {
        integer userid PK, FK
        bigint notification_id PK, FK
        timestamptz read_at "default now()"
    }

    notification_status {
        integer userid PK, FK
        timestamptz last_seen_at "default now()"
    }

    users ||--o{ reviews : writes
    media ||--o{ reviews : receives
    users ||--o{ favorite : marks
    media ||--o{ favorite : "is favorited in"
    reviews ||--o| notifications : "triggers (no FK)"
    media ||--o{ notifications : "about (no FK)"
    users ||--o{ notification_reads : reads
    notifications ||--o{ notification_reads : "read by"
    users ||--o| notification_status : has
```

`media` has a unique constraint on `(name, type)`. `notifications.review_id`
and `notifications.mediaid` are filled by the trigger and have no foreign key.

## Database views and trigger

```mermaid
flowchart LR
    media[(media)]
    reviews[(reviews)]
    notifications[(notifications)]

    subgraph views[Views: media LEFT JOIN reviews, AVG rating rounded to 2]
        movies[movies<br/>type = movie]
        songs[songs<br/>type = song]
        webshows[webshows<br/>type = show]
    end

    media --> movies & songs & webshows
    reviews --> movies & songs & webshows

    reviews -- AFTER INSERT<br/>review_insert_trigger --> fn[[notify_new_review]]
    fn -- INSERT review_id, mediaid --> notifications
```

| Consumer | Tables / views used |
|---|---|
| `user.py` | `users`, `reviews`, `media` |
| `mediaFactory.py` | `media`, `favorite`, views `movies` / `songs` / `webshows` |
| `review_insertion.py` | `media`, `reviews` |
| `reviewFactory.py` | `reviews`, `media` |
| `recommendation.py` | `reviews`, `media` |
| `notification.py` | `notifications`, `reviews`, `media`, `favorite`, `notification_reads` |
