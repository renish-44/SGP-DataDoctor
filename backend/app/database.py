import logging
import re
from datetime import datetime, timezone
from typing import Optional
import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from .config import get_settings

logger = logging.getLogger(__name__)

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


def _mask_mongo_uri(uri: str) -> str:
    return re.sub(r"://([^:@/]+):([^@/]+)@", r"://\1:***@", uri)


def _create_motor_client(uri: str) -> AsyncIOMotorClient:
    kwargs = {"serverSelectionTimeoutMS": 5000}
    if uri.startswith("mongodb+srv://") or "tls=true" in uri.lower():
        kwargs["tlsCAFile"] = certifi.where()
    return AsyncIOMotorClient(uri, **kwargs)


async def connect_to_mongo() -> None:
    global _client, _db
    settings = get_settings()
    if "<db_password>" in settings.MONGODB_URI:
        logger.warning(
            "MONGODB_URI in backend/.env still contains the '<db_password>' placeholder. "
            "Replace it with your MongoDB Atlas password before running live requests."
        )
        return
    _client = _create_motor_client(settings.MONGODB_URI)
    _db = _client[settings.MONGODB_DB]
    try:
        await _client.admin.command("ping")
        await create_indexes(_db)
        await seed_demo_user(_db)
        await seed_admin_user(_db)
        logger.info("Connected to MongoDB database '%s'", settings.MONGODB_DB)
    except Exception as exc:
        logger.warning(
            "MongoDB ping failed at startup (%s). Ensure MongoDB is reachable at %s.",
            exc,
            _mask_mongo_uri(settings.MONGODB_URI),
        )


async def close_mongo_connection() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    settings = get_settings()
    await db.users.create_index("email", unique=True)
    await db.users.create_index([("role", 1), ("account_status", 1)])
    await db.users.create_index([("created_at", -1)])
    await db.datasets.create_index([("user_id", 1), ("uploaded_at", -1)])
    await db.analysis_reports.create_index([("user_id", 1), ("dataset_id", 1), ("created_at", -1)])
    await db.cleaning_jobs.create_index([("user_id", 1), ("dataset_id", 1), ("created_at", -1)])
    await db.audit_reports.create_index([("user_id", 1), ("timestamp", -1)])
    await db.reports.create_index([("user_id", 1), ("created_at", -1)])
    await db.password_resets.create_index("token", unique=True)
    await db.login_logs.create_index([("timestamp", -1)])
    await db.login_logs.create_index([("email", 1), ("timestamp", -1)])
    await db.login_logs.create_index([("status", 1), ("timestamp", -1)])
    await db.login_logs.create_index([("user_id", 1), ("timestamp", -1)])
    await db.login_logs.create_index(
        "timestamp",
        expireAfterSeconds=settings.LOGIN_LOG_RETENTION_DAYS * 86400,
    )
    await db.activity_logs.create_index([("timestamp", -1)])
    await db.activity_logs.create_index([("user_id", 1), ("timestamp", -1)])
    await db.activity_logs.create_index([("action", 1), ("timestamp", -1)])


async def seed_demo_user(db: AsyncIOMotorDatabase) -> None:
    """Create the demo account in MongoDB when running in development mode."""
    settings = get_settings()
    if settings.ENVIRONMENT != "development" or not settings.ENABLE_DEMO_USER:
        return

    email = settings.DEMO_USER_EMAIL.lower().strip()
    if not email or not settings.DEMO_USER_PASSWORD:
        return

    existing = await db.users.find_one({"email": email})
    if existing:
        return

    from .utils.security import hash_password

    await db.users.insert_one({
        "name": settings.DEMO_USER_NAME,
        "email": email,
        "password_hash": hash_password(settings.DEMO_USER_PASSWORD),
        "role": "user",
        "account_status": "active",
        "ai_provider": "ollama",
        "ai_model": None,
        "ai_api_key": None,
        "is_demo": True,
        "last_login": None,
        "created_at": datetime.now(timezone.utc),
    })
    logger.info("Seeded development demo user '%s'", email)


async def seed_admin_user(db: AsyncIOMotorDatabase) -> None:
    """Create the initial administrator account in MongoDB once if not already present."""
    settings = get_settings()
    if not settings.ENABLE_ADMIN_SEED:
        return

    email = settings.ADMIN_EMAIL.lower().strip()
    if not email or not settings.ADMIN_PASSWORD:
        return

    existing_admin = await db.users.find_one({"$or": [{"email": email}, {"role": "admin"}]})
    if existing_admin:
        return

    from .utils.security import hash_password

    await db.users.insert_one({
        "name": settings.ADMIN_NAME,
        "email": email,
        "password_hash": hash_password(settings.ADMIN_PASSWORD),
        "role": "admin",
        "account_status": "active",
        "ai_provider": "ollama",
        "ai_model": None,
        "ai_api_key": None,
        "must_change_password": settings.ADMIN_PASSWORD == "admin123",
        "last_login": None,
        "created_at": datetime.now(timezone.utc),
    })
    logger.info("Seeded initial administrator account '%s'", email)


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        settings = get_settings()
        client = _create_motor_client(settings.MONGODB_URI)
        return client[settings.MONGODB_DB]
    return _db
