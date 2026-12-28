import json
import os
import secrets
from pathlib import Path
import getpass

from redis_cache import redis_client
from user import user
from customlogging import logger


SESSION_KEY = "active_session"
SESSION_TTL = 300


# Atomic session validation + TTL renewal
VALIDATE_SESSION_SCRIPT = """
local session = redis.call('GET', KEYS[1])

if not session then
    return nil
end

local data = cjson.decode(session)

if data.token ~= ARGV[1] then
    return nil
end

redis.call('EXPIRE', KEYS[1], tonumber(ARGV[2]))

return tostring(data.user_id)
"""


# Atomic logout
LOGOUT_SCRIPT = """
local session = redis.call('GET', KEYS[1])

if not session then
    return 0
end

local data = cjson.decode(session)

if data.token ~= ARGV[1] then
    return 0
end

return redis.call('DEL', KEYS[1])
"""


def get_session_file():

    session_path = os.environ.get("MEDIA_SESSION_FILE")

    if session_path:
        return Path(session_path)

    return Path.home() / ".media-review" / "session"


def save_session_token(token):

    session_file = get_session_file()

    session_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    session_file.write_text(
        token,
        encoding="utf-8"
    )


def read_session_token():

    session_file = get_session_file()

    if not session_file.exists():
        return None

    return session_file.read_text(
        encoding="utf-8"
    ).strip()


def remove_session_token():

    session_file = get_session_file()

    session_file.unlink(missing_ok=True)


async def login():

    username = input("ENTER USERNAME: ").strip()

    password = getpass.getpass("ENTER PASSWORD: ")

    account = user(username, password)

    # IMPORTANT: Await credential verification
    await account.checkValidity()

    token = secrets.token_urlsafe(32)

    session_data = {
        "user_id": account._id,
        "token": token
    }

    await redis_client.set(
        SESSION_KEY,
        json.dumps(session_data),
        ex=SESSION_TTL
    )

    save_session_token(token)

    logger.info("LOGIN SUCCESSFUL | user_id=%s", account._id)
    print(f"LOGIN SUCCESSFUL: {username}")
    print(f"SESSION TTL: {SESSION_TTL} seconds")

async def signup():
    print("SIGNING UP")
    username=input("ENTER USERNAME: ")
    password=getpass.getpass("ENTER PASSWORD ")
    userr=user(username,password)
    id=await userr.addUser()
    if id:
        print(f"{username} : USER ADDED SUCCESSFULLY")
    else:
        print(f"SOME ERROR OCCURED WHILE CREATING PLEASE TRY AGAIN")

async def validate_session():

    token = read_session_token()

    if not token:
        return None

    user_id = await redis_client.eval(
        VALIDATE_SESSION_SCRIPT,
        1,
        SESSION_KEY,
        token,
        SESSION_TTL
    )

    if user_id is None:
        logger.warning("SESSION VALIDATION FAILED")
        return None

    return int(user_id)


async def logout():

    token = read_session_token()

    if token:

        await redis_client.eval(
            LOGOUT_SCRIPT,
            1,
            SESSION_KEY,
            token
        )

    remove_session_token()

    logger.info("LOGOUT COMPLETED")
    print("LOGOUT SUCCESSFUL")
