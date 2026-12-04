"""Run the vendor desk:  python3 -m rest_api [--host H] [--port N] [--frozen]

One process, one order book, two APIs on the same port: the REST facade (/vendors/...) and
the legacy endpoint (POST /api/doOrderAction). Docs on /docs.

    --frozen   deterministic clock (from 2026-10-05T09:00:00Z, one minute per new note)
               and sequential uuid5 note ids, so that printed examples are reproducible
"""
import argparse
import sys

import uvicorn

from orderbook.clock import TickingClock, sequential_ids
from orderbook.store import OrderBook
from rest_api.app import create_app


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python3 -m rest_api",
                                     description="MboaChop vendor desk: REST facade + legacy endpoint")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--frozen", action="store_true",
                        help="deterministic clock and ids for reproducible output")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.frozen:
        book = OrderBook.from_seed(clock=TickingClock(), new_id=sequential_ids())
    else:
        book = OrderBook.from_seed()
    print(f"MboaChop vendor desk on http://{args.host}:{args.port}  (facade /vendors/..., "
          f"legacy POST /api/doOrderAction, docs /docs)"
          f"{'  [frozen clock and ids]' if args.frozen else ''}", flush=True)
    uvicorn.run(create_app(book), host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    sys.exit(main())
