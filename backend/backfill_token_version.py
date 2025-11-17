import os
from datetime import datetime
from urllib.parse import quote_plus

import bcrypt
from pymongo import MongoClient, ASCENDING
from config import (
    DATABASE_NAME,
    MONGODB_USERNAME_DEV,
    MONGODB_PASSWORD_DEV,
    ENV,
)

_ATLAS_CLUSTER_HOST = "cluster0.pxywuda.mongodb.net"

_MONGO_URI_OVERRIDE = os.getenv("MONGO_URI")

def build_mongo_uri() -> str:
    if _MONGO_URI_OVERRIDE:
        return _MONGO_URI_OVERRIDE

    if not (MONGODB_USERNAME_DEV and MONGODB_PASSWORD_DEV):
        raise RuntimeError("Missing MONGODB_USERNAME_DEV / MONGODB_PASSWORD_DEV in .env")

    user = quote_plus(MONGODB_USERNAME_DEV)
    pwd  = quote_plus(MONGODB_PASSWORD_DEV)
    return (
        f"mongodb+srv://{user}:{pwd}@{_ATLAS_CLUSTER_HOST}"
        f"/?retryWrites=true&w=majority&appName=SeedUsers"
    )

if not DATABASE_NAME:
    raise RuntimeError("Missing DATABASE_NAME in .env")

DB_NAME   = DATABASE_NAME
COLL_NAME = "users"

def main():
    uri = build_mongo_uri()
    client = MongoClient(uri)
    db = client[DB_NAME]
    users = db[COLL_NAME]


    res1 = users.update_many(
        {"token_version": {"$exists": False}},
        {"$set": {"token_version": 0}}
    )
    print("Backfilled missing token_version:", res1.modified_count)

    # 2) Coerce strings to int (optional)
    res2 = users.update_many(
        {"token_version": {"$type": "string"}},
        [{"$set": {"token_version": {"$toInt": "$token_version"}}}]
    )
    print("Coerced string token_version:", res2.modified_count)

    # 3) Indexes (idempotent)
    users.create_index([("user_id", ASCENDING)], unique=True)
    users.create_index([("email", ASCENDING)], unique=True)
    users.create_index([("reset_password.token_hash", ASCENDING)])
    users.create_index([("reset_password.used", ASCENDING), ("reset_password.expires_at", ASCENDING)])

    print("Done.")

if __name__ == "__main__":
    main()