"""Runs agents' tasks. Start as many of these processes as you need: python -m app.worker"""
import logging
import signal
import threading

from . import engine
from .config import get_settings
from .db import SessionLocal

log = logging.getLogger("agency.worker")
stop = threading.Event()


def run_one() -> bool:
    with SessionLocal() as db:
        claimed = engine.claim(db)
        if claimed:
            engine.execute(db, *claimed)
    return bool(claimed)


def loop() -> None:
    while not stop.is_set():
        try:
            if run_one():
                continue
        except Exception:
            # The task keeps its lease and is retried by recover_expired when it runs out.
            log.exception("Task run crashed")
        stop.wait(get_settings().worker_poll_seconds)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    threads = [threading.Thread(target=loop, daemon=True) for _ in range(get_settings().worker_threads)]
    for thread in threads:
        thread.start()
    log.info("Worker started with %s threads", len(threads))
    while not stop.wait(15):
        try:
            with SessionLocal() as db:
                recovered = engine.recover_expired(db)
            if recovered:
                log.warning("Recovered %s interrupted tasks", recovered)
        except Exception:
            log.exception("Recovery check failed")
    log.info("Stopping after current tasks finish")
    for thread in threads:
        thread.join(get_settings().model_timeout_seconds + 10)


if __name__ == "__main__":
    main()
