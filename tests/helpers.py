from homefinder.models import Listing

BASE = dict(id="a", title="A home", city="Oakland", area="East Bay", beds=1, baths=1.0, sqft=600, rent=1800,
            deposit=1000, fee=40, special=0, utilities=170, utilities_included=False, parking="Street",
            parking_cost=0, laundry="Shared", pets=True, transit="BART", transit_minutes=8, photo="a.jpg",
            more_photos="", has_address=True, check="Confirmed", pay_first=False, owner_away=False, about="")


def home(**changes) -> Listing:
    return Listing(**{**BASE, **changes})
