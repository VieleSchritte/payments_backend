import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.exception_handlers import register_exception_handlers
from app.api.v1.api import v1_router
from app.broker import broker, ensure_topology
from app.db.session import get_session_manager
from app.logging_config import configure_logging
from app.tasks.rabbit.outbox_relay import run_outbox_relay

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await broker.connect()
    await ensure_topology()
    stop_event = asyncio.Event()
    relay_task = asyncio.create_task(run_outbox_relay(stop_event))
    logger.info("API started", extra={"outbox_relay": "running"})
    try:
        yield
    finally:
        stop_event.set()
        await relay_task
        await broker.close()
        await get_session_manager().close()
        logger.info("API stopped")


app = FastAPI(title="Payments Processing Service", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(v1_router, prefix="/api/v1")
