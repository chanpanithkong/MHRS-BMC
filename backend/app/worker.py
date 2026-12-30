"""Standalone Redis-Coordinated Background Worker (1m ghost-release, 30m pantry alerts, 15m IT checks, signage offline)."""

import asyncio
from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.signage import SignageDevice
from app.services.catering_service import run_pantry_alert_sweep
from app.services.ghost_release import run_ghost_release_sweep
from app.services.it_support_service import run_it_tech_check_and_sla_sweep

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [emrs-worker] %(message)s")
logger = logging.getLogger("emrs-worker")


async def mark_offline_signage_devices() -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    async with AsyncSessionLocal() as db:
        devs = (
            await db.execute(select(SignageDevice).where(SignageDevice.status == "online", SignageDevice.is_active.is_(True)))
        ).scalars().all()
        changed = 0
        for d in devs:
            if d.last_heartbeat_at:
                hb = d.last_heartbeat_at if d.last_heartbeat_at.tzinfo else d.last_heartbeat_at.replace(tzinfo=timezone.utc)
                if hb < cutoff:
                    d.status = "offline"
                    changed += 1
        if changed:
            await db.commit()
        return changed


async def run_sweep_cycle() -> None:
    lock_acquired = True
    redis_client = None
    try:
        import redis.asyncio as aioredis

        redis_client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2.0, socket_timeout=2.0)
        lock_acquired = bool(await redis_client.set("lock:emrs:worker_sweep", "1", nx=True, ex=50))
    except Exception:
        redis_client = None
        lock_acquired = True

    if not lock_acquired:
        if redis_client:
            await redis_client.aclose()
        return

    try:
        async with AsyncSessionLocal() as db:
            ghosts = await run_ghost_release_sweep(db)
            pantry = await run_pantry_alert_sweep(db)
            it_chk = await run_it_tech_check_and_sla_sweep(db)
            await db.commit()
        offline = await mark_offline_signage_devices()
        logger.info("Sweep complete: ghost_released=%s pantry_alerts=%s it_sla=%s signage_offline=%s", ghosts, pantry, it_chk, offline)
    except Exception as exc:
        logger.exception("Worker sweep error: %s", exc)
    finally:
        if redis_client:
            try:
                await redis_client.aclose()
            except Exception:
                pass


async def main() -> None:
    logger.info("Starting EMRS background worker (60s sweep interval)")
    while True:
        await run_sweep_cycle()
        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
