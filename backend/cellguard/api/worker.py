"""Run a job in a separate process that can be stopped.

The web server stays responsive, a stuck solver is killed at the time budget, and a client that
disconnects (Cancel) takes its process down with it.
"""

import asyncio
import multiprocessing
import time
from collections.abc import AsyncGenerator
from multiprocessing.connection import Connection
from typing import Any

Event = dict[str, Any]
GRACE_SECONDS = 15  # process start-up and shutdown on top of the solving budget


def _child(name: str, payload: dict[str, Any], budget: float, pipe: Connection) -> None:
    try:
        from cellguard.api.jobs import run

        for event in run(name, payload, budget):
            pipe.send(event)
    except Exception:  # never send a traceback: it could contain table contents
        pipe.send({"type": "error", "code": "failed", "message": "The calculation failed."})
    finally:
        pipe.close()


async def stream(name: str, payload: dict[str, Any], budget: float) -> AsyncGenerator[Event, None]:
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=_child, args=(name, payload, budget, sender), daemon=True)
    process.start()
    sender.close()
    stop = time.monotonic() + budget + GRACE_SECONDS
    try:
        while True:
            if time.monotonic() > stop:
                yield {"type": "error", "code": "timeout",
                       "message": "The time limit was reached. Unfinished cells are unverified."}
                return
            try:
                if not receiver.poll():
                    await asyncio.sleep(0.01)
                    continue
                event = receiver.recv()
            except (EOFError, BrokenPipeError):  # the process finished; Windows raises on poll
                return
            yield event
    finally:
        process.kill()
        process.join(5)
        receiver.close()
