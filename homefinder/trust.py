"""Look for the signs of a fake listing."""

from statistics import median

from .budget import settings
from .models import Listing


def warning_signs(listing: Listing, everyone: list[Listing]) -> list[str]:
    signs = []
    similar = [x.rent for x in everyone if x.id != listing.id and abs(x.beds - listing.beds) <= 1]
    if len(similar) >= 3 and listing.rent < median(similar) * settings()["rules"]["low_price_share"]:
        signs.append(f"The rent is far below similar homes, which are around ${median(similar):,.0f}")
    if any(x.photo == listing.photo and x.check == "Confirmed" for x in everyone if x.id != listing.id):
        signs.append("The photo belongs to another listing")
    if listing.pay_first:
        signs.append("It asks for money before a viewing")
    if listing.owner_away:
        signs.append("The owner says they are away and cannot show it")
    if not listing.has_address:
        signs.append("There is no address")
    return signs


def looks_fake(signs: list[str]) -> bool:
    """One sign can be an honest mistake. Two or more is a pattern."""
    return len(signs) >= 2
