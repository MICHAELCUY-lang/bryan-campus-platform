"""Generate bounded HTTP load to observe the 60 percent CPU HPA target."""

import asyncio
import time

import httpx

URL = "http://52.23.188.222/api/episodes"
DURATION = 100
WORKERS = 20


async def worker(client: httpx.AsyncClient, until: float) -> tuple[int, int]:
    success = 0
    errors = 0
    while time.monotonic() < until:
        try:
            response = await client.get(URL)
            success += response.status_code == 200
            errors += response.status_code != 200
        except httpx.HTTPError:
            errors += 1
    return success, errors


async def main() -> None:
    until = time.monotonic() + DURATION
    async with httpx.AsyncClient(timeout=10) as client:
        results = await asyncio.gather(*(worker(client, until) for _ in range(WORKERS)))
    successes = sum(x[0] for x in results)
    errors = sum(x[1] for x in results)
    print(f"duration={DURATION}s workers={WORKERS} success={successes} errors={errors}")


if __name__ == "__main__":
    asyncio.run(main())
