import asyncio
import logging
import threading

import anyio
import psycopg
from fastapi import WebSocket, WebSocketDisconnect

from .db import SessionLocal, psycopg_url
from .events import CHANNEL
from .security import user_from_token

log = logging.getLogger("live")


class LiveHub:
    def __init__(self):
        self.queues: set[asyncio.Queue] = set()
        self.stopping = threading.Event()
        self.listening = threading.Event()

    def start(self):
        self.stopping.clear()
        self.listening.clear()
        self.loop = asyncio.get_running_loop()
        self.thread = threading.Thread(target=self.listen, daemon=True)
        self.thread.start()

    def listen(self):
        while not self.stopping.is_set():
            try:
                with psycopg.connect(psycopg_url(), autocommit=True) as connection:
                    connection.execute(f"LISTEN {CHANNEL}")
                    self.listening.set()
                    while not self.stopping.is_set():
                        for notice in connection.notifies(timeout=1):
                            self.loop.call_soon_threadsafe(self.broadcast, notice.payload)
            except psycopg.OperationalError:
                self.listening.clear()
                log.warning("Canlı yayın bağlantısı koptu, yeniden denenecek")
                self.stopping.wait(2)

    def broadcast(self, payload: str):
        for queue in self.queues:
            if queue.full():
                queue.get_nowait()  # Yavaş istemcide en eski olay düşer.
            queue.put_nowait(payload)

    async def stop(self):
        self.stopping.set()
        await asyncio.to_thread(self.thread.join, 3)


def token_is_valid(token: str) -> bool:
    with SessionLocal() as db:
        return user_from_token(db, token) is not None


async def serve(hub: LiveHub, socket: WebSocket):
    await socket.accept()
    try:
        # Token günlüklerde görünmesin diye URL yerine ilk mesajda gönderilir.
        with anyio.fail_after(5):
            token = await socket.receive_text()
    except TimeoutError:
        await socket.close(4401)
        return
    except WebSocketDisconnect:
        return
    if not await asyncio.to_thread(token_is_valid, token):
        await socket.close(4401)
        return

    queue: asyncio.Queue = asyncio.Queue(maxsize=200)
    hub.queues.add(queue)
    try:
        async with anyio.create_task_group() as group:
            async def send():
                try:
                    await socket.send_text('{"type":"ready"}')
                    while True:
                        await socket.send_text(await queue.get())
                except WebSocketDisconnect:
                    group.cancel_scope.cancel()

            group.start_soon(send)
            try:
                while True:
                    await socket.receive_text()
            except WebSocketDisconnect:
                group.cancel_scope.cancel()
    finally:
        hub.queues.discard(queue)
