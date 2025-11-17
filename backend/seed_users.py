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

# Creating account
TEST_USERS = [
    {"user_id": "DemoBankA", "email": "DemoBankA@gmail.com", "password": "Password123!", "status": "active"},
    {"user_id": "DemoBankB", "email": "demobankB@gmail.com", "password": "Password123!", "status": "active"},
    {"user_id": "DemoBankC", "email": "demobankC@gmail.com", "password": "Password123!", "status": "active"}
]

def main():
    uri = build_mongo_uri()
    client = MongoClient(uri)
    db = client[DB_NAME]
    users = db[COLL_NAME]

    users.create_index([("user_id", ASCENDING)], unique=True, name="uq_user_user_id")
    users.create_index([("email",   ASCENDING)], unique=True, name="uq_user_email")

    now = datetime.utcnow()
    for u in TEST_USERS:
        pw_hash = bcrypt.hashpw(u["password"].encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        doc = {
            "user_id":       u["user_id"],
            "email":         u["email"],
            "password_hash": pw_hash,
            "status":        u["status"],
            "created_at":    now,
            "updated_at":    now,
            "token_version":    0,
        }
        users.update_one({"user_id": u["user_id"]}, {"$setOnInsert": doc}, upsert=True)

    safe_uri = uri.replace(MONGODB_PASSWORD_DEV, "***") if MONGODB_PASSWORD_DEV else uri
    print(f"[seed] ENV={ENV} DB={DB_NAME} COLL={COLL_NAME}")
    print(f"[seed] URI={safe_uri}")
    print("Seeded users:")
    for d in users.find({}, {"_id": 0, "user_id": 1, "email": 1, "status": 1}):
        print(d)

if __name__ == "__main__":
    main()
