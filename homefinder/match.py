"""Judge every home against one person's budget and wishes, and say why."""

import math

from .budget import TYPICAL_UTILITIES, make_budget, salary_needed, settings
from .models import Budget, Fit, Listing, Match, Person
from .trust import looks_fake, warning_signs

WANTS = {
    "parking": ("off-street parking", lambda x: x.parking in ("Garage", "Carport", "Driveway")),
    "laundry": ("laundry in the unit", lambda x: x.laundry == "In unit"),
    "pets": ("pets allowed", lambda x: x.pets),
}


def money(amount: float) -> str:
    return f"${amount:,.0f}"


def judge(listing: Listing, person: Person, budget: Budget, everyone: list[Listing]) -> Match:
    rules, weights = settings()["rules"], settings()["score"]
    parking = listing.parking_cost if person.has_car else 0
    monthly = listing.rent + (0 if listing.utilities_included else listing.utilities) + parking
    left = budget.take_home - monthly - budget.bills
    keep = budget.take_home * rules["keep_share"]
    income_ok = person.salary / 12 >= listing.rent * rules["income_multiple"]
    fits, reasons, points = [Fit.GREAT], [], {}

    # Money. A home over either limit is over budget, however nice it is.
    needed = salary_needed(listing.rent, monthly, person)
    if not income_ok or left < keep:
        fits.append(Fit.OVER)
        if not income_ok:
            reasons.append(("bad", f"Landlords usually ask for {money(listing.rent * rules['income_multiple'] * 12)} a year for this rent"))
        if left < keep:
            reasons.append(("bad", f"It leaves {money(max(left, 0))} a month, and your floor is {money(keep)}"))
        points["budget"] = 0
    else:
        # Full points up to 60% of the most this person can spend, then fewer as the full cost climbs.
        used = monthly / (budget.max_rent + TYPICAL_UTILITIES)
        points["budget"] = round(weights["budget"] * (1 - 0.3 * min(1, max(0, used - 0.6) / 0.4)))
        over_target = listing.rent - budget.target_rent
        reasons.append(("good", f"You would keep {money(left)} a month after rent and every bill"))
        if over_target > 0:
            fits.append(Fit.GOOD)
            reasons.append(("warn", f"Rent is {money(over_target)} over your {money(budget.target_rent)} target, but inside your limit"))
        else:
            reasons.append(("good", f"Rent is {money(-over_target)} under your target"))
    if listing.utilities_included:
        reasons.append(("good", "Utilities are part of the rent"))

    # Place
    if not person.areas or listing.area in person.areas:
        points["area"] = weights["area"]
    else:
        points["area"] = round(weights["area"] * 0.3)
        fits.append(Fit.GOOD)
        reasons.append(("warn", f"{listing.area} is outside the areas you picked"))
    close = listing.transit_minutes
    points["transit"] = round(weights["transit"] * (1 if close <= 10 else 0.6 if close <= 20 else 0.2))
    reasons.append(("good" if close <= 10 else "warn", f"{close} minute walk to {listing.transit}"))

    # Wishes
    missing = [WANTS[w][0] for w in sorted(person.wants) if not WANTS[w][1](listing)]
    met = len(person.wants) - len(missing)
    points["wants"] = round(weights["wants"] * (met / len(person.wants) if person.wants else 1))
    if missing:
        fits.append(Fit.STRETCH)
        reasons.append(("bad", "Missing " + " and ".join(missing)))
    elif person.wants:
        reasons.append(("good", "Has everything you asked for"))

    # Trust
    signs = warning_signs(listing, everyone)
    if looks_fake(signs):
        fits.append(Fit.SCAM)
        reasons = [("bad", s) for s in signs]
    elif listing.check != "Confirmed":
        fits.append(Fit.GOOD)
        reasons.append(("warn", f"{listing.check}: find it on the owner's own site before you pay anything"))

    cash = listing.rent + listing.deposit + listing.fee - listing.special
    gap = max(0, cash - person.saved)
    months = math.ceil(gap / budget.savings) if budget.savings else (0 if not gap else None)
    fit = max(fits)
    return Match(listing, fit, 0 if fit is Fit.SCAM else sum(points.values()), monthly, left, cash, months,
                 needed, points, reasons)


def find_homes(listings: list[Listing], person: Person) -> tuple[Budget, list[Match]]:
    """The best homes first. Possible scams are always last, and are never hidden."""
    budget = make_budget(person)
    matches = [judge(x, person, budget, listings) for x in listings
               if x.beds in person.beds or looks_fake(warning_signs(x, listings))]
    return budget, sorted(matches, key=lambda m: (m.fit, -m.score, m.monthly, m.listing.id))
