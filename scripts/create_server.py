"""Create and run a simple ASGI application running on Uvicorn server.
This script will server as reference an will slowly be replaced with our
custom implementations.
"""

import time
import uvicorn  # type: ignore
from typing import Any, MutableMapping, Callable, Awaitable
from prettyprinter import pprint  # type: ignore

type Scope = MutableMapping[str, Any]
type Message = MutableMapping[str, Any]
type Receive = Callable[[], Awaitable[Message]]
type Send = Callable[[Message], Awaitable[None]]
type ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]


class LogMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()

        async def wrapped_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                print(f" -> Middleware detected response status: {message['status']}")
            await send(message)

        await self.app(scope, receive, wrapped_send)

        end_time = time.perf_counter()
        print(f"[LogMiddleware] Request took {end_time - start_time:.4f} seconds")


async def handle_lifespan(scope: Scope, receive: Receive, send: Send) -> None:
    while True:
        message = await receive()
        print("[Lifespan] Received message:")
        pprint(message)

        match message["type"]:
            case "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            case "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                break


async def handle_http(scope: Scope, receive: Receive, send: Send) -> None:
    while True:
        message = await receive()
        print("[HTTP] Received message:")
        pprint(message)

        if message["type"] == "http.disconnect":
            return

        if not message["more_body"]:
            break

    response_header = {
        "type": "http.response.start",
        "status": 200,
        "headers": [
            [b"content-type", b"text/plain"],
        ],
    }
    await send(response_header)
    response_body = {
        "type": "http.response.body",
        "body": b"Hello, world!",
    }
    await send(response_body)


async def app(scope: Scope, receive: Receive, send: Send) -> None:
    print(" ------ Beginning conenction. ------")
    print("[App] Scope:")
    pprint(scope)

    match scope["type"]:
        case "lifespan":
            await handle_lifespan(scope, receive, send)
        case "http":
            await handle_http(scope, receive, send)

    print(" ------ Ending conenction. ------")


def main():
    app_with_middleware = LogMiddleware(app)
    uvicorn.run(app_with_middleware, port=5000, log_level="info", use_colors=False)


if __name__ == "__main__":
    main()
