"""Start everything: receivers, supervision, Home Assistant link and web page."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
from pathlib import Path

from aiohttp import web

from .absoluta import Absoluta
from .cameras import Cameras
from .core import Core, TcpReceiver, UdpReceiver
from .ha import HomeAssistant
from .phone import Phone
from .store import Store
from .web import Web

DC09_PORT = 9500
FIBRO_PORT = 3061
PHONE_PORT = 4573
WEB_PORT = 8099


async def main() -> None:
    data = Path(os.environ.get("CRA_DATA", "/data"))
    options = {}
    if (data / "options.json").exists():
        options = json.loads((data / "options.json").read_text())
    level = {"detalle": logging.DEBUG, "avisos": logging.WARNING}.get(options.get("registro"), logging.INFO)
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s", datefmt="%d/%m %H:%M:%S")
    logging.getLogger("cra").setLevel(level)
    log = logging.getLogger("cra")

    store = Store(str(data / "cra.db"))
    core = Core(store)
    absoluta = Absoluta(options)
    core.absoluta = absoluta
    if absoluta.ready:
        log.info("Bridge con BOSS ABS Install activado (sesion ITv2 compartida)")
    await core.start()
    home = HomeAssistant(core)
    cameras = Cameras(core, home, data / "fotos")
    phone = Phone(core)
    runner = web.AppRunner(Web(core, home, cameras, phone, absoluta).app(), access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", WEB_PORT).start()

    loop = asyncio.get_running_loop()
    server = await asyncio.start_server(TcpReceiver(core, DC09_PORT), "0.0.0.0", DC09_PORT)
    calls = await asyncio.start_server(phone, "0.0.0.0", PHONE_PORT)
    udp = [
        (await loop.create_datagram_endpoint(lambda p=port: UdpReceiver(core, p), ("0.0.0.0", port)))[0]
        for port in (DC09_PORT, FIBRO_PORT)
    ]
    log.info("Receptora en marcha: SIA DC-09 en %d (TCP y UDP), escucha Fibro en %d (UDP)", DC09_PORT, FIBRO_PORT)

    stop = asyncio.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(name, stop.set)
        except NotImplementedError:  # Windows, only used for development
            pass
    tasks = [asyncio.create_task(core.watch()), asyncio.create_task(home.run()), asyncio.create_task(stop.wait())]
    # If any of them dies, stop: the Supervisor restarts the whole receiver.
    done, _ = await asyncio.wait(tasks[:1] + tasks[2:], return_when=asyncio.FIRST_COMPLETED)
    server.close()
    calls.close()
    for transport in udp:
        transport.close()
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await runner.cleanup()
    await store.close()
    for task in done:
        if not stop.is_set() and task.exception():
            raise task.exception()


if __name__ == "__main__":
    asyncio.run(main())
