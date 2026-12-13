import asyncio
import logging
import threading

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
    queue: asyncio.Queue = asyncio.Queue(maxsize=200)
    tasks = []
    try:
        # Token günlüklerde görünmesin diye URL yerine ilk mesajda gönderilir.
        token = await asyncio.wait_for(socket.receive_text(), timeout=5)
        if not await asyncio.to_thread(token_is_valid, token):
            await socket.close(4401)
            return
        hub.queues.add(queue)
        await socket.send_text('{"type":"ready"}')

        async def send():
            while True:
                await socket.send_text(await queue.get())

        async def receive():
            while True:
                await socket.receive_text()

        tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except TimeoutError:
        await socket.close(4401)
    except WebSocketDisconnect:
        pass
    finally:
        hub.queues.discard(queue)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
