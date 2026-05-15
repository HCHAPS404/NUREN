"""Seed the 4 demo users from the spec (Carlos, María, Andrés, Isabel).

Idempotent: re-running upserts the same users without duplicating.

Run inside the backend container:
    docker compose exec backend python -m scripts.seed_users
"""

from __future__ import annotations

import asyncio
import logging
import uuid

from sqlalchemy import text

from app.core.database import async_session_factory
from app.security.jwt_handler import hash_password

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("seed_users")

USERS = [
    {
        "user_token": str(uuid.UUID("11111111-1111-1111-1111-111111111111")),
        "username": "carlos.mendoza@ambulancia.test",
        "password": "Test@Param2026!",
        "role": "paramedic",
        "full_name": "Carlos Mendoza",
        "country_code": "CO",
    },
    {
        "user_token": str(uuid.UUID("22222222-2222-2222-2222-222222222222")),
        "username": "maria.torres@urgencias.test",
        "password": "Test@Nurse2026!",
        "role": "nurse",
        "full_name": "María Torres",
        "country_code": "CO",
    },
    {
        "user_token": str(uuid.UUID("33333333-3333-3333-3333-333333333333")),
        "username": "andres.vargas@medico.test",
        "password": "Test@Doctor2026!",
        "role": "doctor",
        "full_name": "Andrés Vargas",
        "country_code": "CO",
    },
    {
        "user_token": str(uuid.UUID("44444444-4444-4444-4444-444444444444")),
        "username": "isabel.ramos@familiar.test",
        "password": "Test@Legal2026!",
        "role": "legal_representative",
        "full_name": "Isabel Ramos",
        "country_code": "CO",
    },
]


UPSERT_SQL = text(
    """
    INSERT INTO user_accounts
        (user_token, username, password_hash, role, full_name, country_code, is_active)
    VALUES
        (:user_token, :username, :password_hash, :role, :full_name, :country_code, TRUE)
    ON CONFLICT (username) DO UPDATE SET
        password_hash = EXCLUDED.password_hash,
        role          = EXCLUDED.role,
        full_name     = EXCLUDED.full_name,
        country_code  = EXCLUDED.country_code,
        is_active     = TRUE
    """
)


async def main() -> None:
    async with async_session_factory() as session:
        for user in USERS:
            await session.execute(
                UPSERT_SQL,
                {
                    "user_token": user["user_token"],
                    "username": user["username"],
                    "password_hash": hash_password(user["password"]),
                    "role": user["role"],
                    "full_name": user["full_name"],
                    "country_code": user["country_code"],
                },
            )
        await session.commit()
    logger.info("seeded %d test users", len(USERS))


if __name__ == "__main__":
    asyncio.run(main())
