"""Start Home Finder:  python -m homefinder"""

import argparse
import webbrowser
from datetime import date
from pathlib import Path

from .listings import read_listings
from .match import find_homes, money
from .models import Person
from .server import make_server
from .store import HomeStore

ROOT = Path(__file__).parent.parent


def main():
    parser = argparse.ArgumentParser(prog="homefinder", description="Find homes that fit a salary.")
    parser.add_argument("--listings", type=Path, default=ROOT / "listings.csv", help="a CSV file of homes")
    parser.add_argument("--salary", type=int, help="print the matches for this salary instead of opening the page")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    homes, problems = read_listings(args.listings)
    for problem in problems:
        print("Left out.", problem)

    if args.salary:
        budget, matches = find_homes(homes, Person(salary=args.salary))
        print(f"Take-home {money(budget.take_home)} a month. Aim for {money(budget.target_rent)}, "
              f"and stay under {money(budget.max_rent)}.\n")
        for m in matches:
            print(f"{m.fit.label:<14}{m.score:>3}  {money(m.listing.rent):>7}  {m.listing.title}, {m.listing.city}")
        return

    store = HomeStore(ROOT / "data" / "homes.db")
    store.record(homes, date.today().isoformat())
    server = make_server(homes, store, args.port)
    address = f"http://127.0.0.1:{args.port}"
    print(f"Home Finder is open at {address}\nPress Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.close()


if __name__ == "__main__":
    main()
