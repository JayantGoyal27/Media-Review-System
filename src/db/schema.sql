CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username text NOT NULL UNIQUE,
    password text NOT NULL CHECK (length(password) >= 6),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE media (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL,
    type text NOT NULL CHECK (type = ANY (ARRAY['movie'::text, 'song'::text, 'show'::text])),
    genre text NOT NULL,
    CONSTRAINT unique_media_name_type UNIQUE (name, type)
);

CREATE TABLE reviews (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    userid integer NOT NULL REFERENCES users(id),
    mediaid integer NOT NULL REFERENCES media(id),
    ratings integer NOT NULL CHECK (ratings >= 0 AND ratings <= 5),
    comments text
);
CREATE INDEX idx_reviews_mediaid ON reviews(mediaid);
CREATE INDEX idx_reviews_userid ON reviews(userid);

CREATE TABLE favorite (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    userid integer REFERENCES users(id),
    mediaid integer REFERENCES media(id)
);

CREATE TABLE notifications (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    review_id bigint,
    mediaid integer,
    created_at timestamptz DEFAULT now()
);

CREATE TABLE notification_reads (
    userid integer NOT NULL REFERENCES users(id),
    notification_id bigint NOT NULL REFERENCES notifications(id),
    read_at timestamptz DEFAULT now(),
    PRIMARY KEY (userid, notification_id)
);

CREATE TABLE notification_status (
    userid integer PRIMARY KEY REFERENCES users(id),
    last_seen_at timestamptz NOT NULL DEFAULT now()
);

CREATE VIEW movies AS
SELECT m.id, m.name, round(avg(r.ratings), 2) AS rating, m.genre
FROM media m LEFT JOIN reviews r ON r.mediaid = m.id
WHERE m.type = 'movie'
GROUP BY m.id, m.name, m.genre;

CREATE VIEW songs AS
SELECT m.id, m.name, round(avg(r.ratings), 2) AS rating, m.genre
FROM media m LEFT JOIN reviews r ON r.mediaid = m.id
WHERE m.type = 'song'
GROUP BY m.id, m.name, m.genre;

CREATE VIEW webshows AS
SELECT m.id, m.name, round(avg(r.ratings), 2) AS rating, m.genre
FROM media m LEFT JOIN reviews r ON r.mediaid = m.id
WHERE m.type = 'show'
GROUP BY m.id, m.name, m.genre;

CREATE OR REPLACE FUNCTION public.notify_new_review()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO notifications (review_id, mediaid)
    VALUES (NEW.id, NEW.mediaid);
    RETURN NEW;
END;
$$;

CREATE TRIGGER review_insert_trigger
AFTER INSERT ON reviews
FOR EACH ROW EXECUTE FUNCTION notify_new_review();
