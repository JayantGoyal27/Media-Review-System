import os
import re
import secrets
from pathlib import Path
import getpass

from src.db.redis_cache import redis_client
from src.auth.user import user
from src.customlogging import logger


SESSION_PREFIX = "session:"
SESSION_TTL = 300


def session_key(token):
    return f"{SESSION_PREFIX}{token}"


def get_session_file(profile="default"):

    session_path = os.environ.get("MEDIA_SESSION_FILE")

    if session_path:
        return Path(session_path)

    if not re.fullmatch(r"[A-Za-z0-9_-]+", profile):
        raise ValueError("PROFILE MAY ONLY CONTAIN LETTERS, DIGITS, '_' AND '-'")

    return Path.home() / ".media-review" / f"session_{profile}"


def save_session_token(token, profile="default"):

    session_file = get_session_file(profile)

    session_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    session_file.write_text(
        token,
        encoding="utf-8"
    )


def read_session_token(profile="default"):

    session_file = get_session_file(profile)

    if not session_file.exists():
        return None

    return session_file.read_text(
        encoding="utf-8"
    ).strip()


def remove_session_token(profile="default"):

    session_file = get_session_file(profile)

    session_file.unlink(missing_ok=True)


def login(profile="default"):

    username = input("ENTER USERNAME: ").strip()

    password = getpass.getpass("ENTER PASSWORD: ")

    account = user(username, password)

    account.checkValidity()

    # Replace any session this profile already had.
    old_token = read_session_token(profile)
    if old_token:
        redis_client.delete(session_key(old_token))

    token = secrets.token_urlsafe(32)

    redis_client.set(
        session_key(token),
        account._id,
        ex=SESSION_TTL
    )

    save_session_token(token, profile)

    logger.info("LOGIN SUCCESSFUL | user_id=%s | profile=%s", account._id, profile)
    print(f"LOGIN SUCCESSFUL: {username} (profile: {profile})")
    print(f"SESSION TTL: {SESSION_TTL} seconds")


def signup():
    print("SIGNING UP")
    username = input("ENTER USERNAME: ").strip()
    password = getpass.getpass("ENTER PASSWORD ")
    userr = user(username, password)
    id = userr.addUser()
    if id:
        print(f"{username} : USER ADDED SUCCESSFULLY")
    else:
        print("SOME ERROR OCCURED WHILE CREATING PLEASE TRY AGAIN")


def validate_session(profile="default"):

    token = read_session_token(profile)

    if not token:
        return None

    # GETEX reads the session and renews its TTL atomically.
    user_id = redis_client.getex(
        session_key(token),
        ex=SESSION_TTL
    )

    if user_id is None:
        logger.warning("SESSION VALIDATION FAILED | profile=%s", profile)
        return None

    return int(user_id)


def logout(profile="default"):

    token = read_session_token(profile)

    if token:
        redis_client.delete(session_key(token))

    remove_session_token(profile)

    logger.info("LOGOUT COMPLETED | profile=%s", profile)
    print("LOGOUT SUCCESSFUL")