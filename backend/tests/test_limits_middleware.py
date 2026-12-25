import asyncio

from pricepeek.limits import SearchLimits


def request_scope(path="/v1/search"):
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"q=test",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }


async def invoke(app, path="/v1/search"):
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    await app(request_scope(path), receive, send)
    return messages


def response_status(messages):
    return next(message["status"] for message in messages if message["type"] == "http.response.start")


def test_concurrency_limit_rejects_excess_request_without_leaking_slot():
    async def run():
        started = asyncio.Event()
        release = asyncio.Event()

        async def slow_app(scope, receive, send):
            started.set()
            await release.wait()
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        limited = SearchLimits(slow_app, maximum=10, window=60, concurrency=1)
        first = asyncio.create_task(invoke(limited))
        await started.wait()

        rejected = await invoke(limited)
        assert response_status(rejected) == 429
        assert any(
            item["type"] == "http.response.start"
            and (b"retry-after", b"60") in item["headers"]
            for item in rejected
        )

        release.set()
        assert response_status(await first) == 200

        # A rejected request must not consume a slot permanently.
        assert response_status(await invoke(limited)) == 200

    asyncio.run(run())


def test_window_limit_expires_at_boundary_and_ignores_other_paths(monkeypatch):
    import pricepeek.limits as limits_module

    now = [100.0]
    monkeypatch.setattr(limits_module, "monotonic", lambda: now[0])

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def run():
        limited = SearchLimits(app, maximum=1, window=60, concurrency=2)
        assert response_status(await invoke(limited)) == 200
        assert response_status(await invoke(limited)) == 429

        # Health checks do not consume the search budget.
        assert response_status(await invoke(limited, "/health")) == 200
        now[0] = 160.0
        assert response_status(await invoke(limited)) == 200

    asyncio.run(run())
