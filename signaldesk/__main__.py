import argparse

from dotenv import load_dotenv

from .data import ROOT, initialize

load_dotenv(ROOT / ".env")
p = argparse.ArgumentParser()
p.add_argument(
    "command", choices=["start", "seed", "reset"], default="start", nargs="?"
)
p.add_argument("--host", default="127.0.0.1")
p.add_argument("--port", default=8000, type=int)
args = p.parse_args()
if args.command == "start":
    import uvicorn

    uvicorn.run("signaldesk.app:app", host=args.host, port=args.port)
else:
    initialize(reset=args.command == "reset")
    print("Demo data ready.")
