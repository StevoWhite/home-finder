"""The shapes of data the other files share."""

from dataclasses import dataclass, field
from enum import IntEnum


@dataclass(frozen=True)
class Listing:
    id: str
    title: str
    city: str
    area: str
    beds: int                    # 0 means a studio
    baths: float
    sqft: int
    rent: int
    deposit: int
    fee: int
    special: int                 # money off the first month
    utilities: int               # monthly estimate, including internet
    utilities_included: bool
    parking: str                 # Garage, Carport, Driveway, Street or None
    parking_cost: int
    laundry: str
    pets: bool
    transit: str
    transit_minutes: int
    photo: str
    more_photos: str             # file names with a space between them
    has_address: bool
    check: str                   # Confirmed, Partly confirmed or Not confirmed
    pay_first: bool              # asks for money before a viewing
    owner_away: bool
    about: str


@dataclass(frozen=True)
class Person:
    salary: int
    food: int = 430
    transport: int = 300         # car insurance, gas and upkeep, or a transit pass
    other: int = 165             # phone, renters insurance, card or loan payments
    health: int = 150            # health premium taken from pay before tax
    saved: int = 0               # already set aside for moving
    savings_share: float = 0.20
    has_car: bool = True
    beds: frozenset = frozenset({0, 1})
    areas: frozenset = frozenset()       # empty means anywhere
    wants: frozenset = frozenset()       # parking, laundry, pets

    @property
    def bills(self) -> int:
        return self.food + self.transport + self.other


@dataclass(frozen=True)
class Budget:
    taxes: int                   # per month
    take_home: int
    bills: int
    target_rent: int
    max_rent: int
    savings: int
    spending: int                # what is left at the target rent, after bills, utilities and savings


class Fit(IntEnum):
    """Lower is better, so max() keeps the strictest result."""
    GREAT = 0
    GOOD = 1
    STRETCH = 2
    OVER = 3
    SCAM = 4

    @property
    def label(self) -> str:
        return ["Great fit", "Good fit", "Stretch", "Over budget", "Possible scam"][self]


@dataclass
class Match:
    listing: Listing
    fit: Fit
    score: int
    monthly: int                 # rent, utilities and parking
    left: int                    # after this home and every bill
    move_in: int
    months_to_save: int | None   # None when the savings rate is zero
    salary_needed: int
    points: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)      # (good | warn | bad, sentence)
