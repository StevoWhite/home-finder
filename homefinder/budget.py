"""Turn a yearly salary into take-home pay, a target rent and a highest rent."""

import math
import tomllib
from functools import lru_cache
from pathlib import Path

from .models import Budget, Person

SETTINGS = Path(__file__).parent.parent / "settings.toml"
TYPICAL_UTILITIES = 170          # used for the limit, before a listing's own figure is known


@lru_cache
def settings() -> dict:
    return tomllib.loads(SETTINGS.read_text(encoding="utf-8"))


def bracket_tax(income: float, brackets: list) -> float:
    """Tax each slice of income at its own rate."""
    tax, floor = 0.0, 0.0
    for ceiling, rate in brackets:
        if income <= floor:
            break
        tax += (min(income, ceiling) - floor) * rate
        floor = ceiling
    return tax


def yearly_taxes(salary: float, health_per_month: float = 0) -> float:
    t = settings()["tax"]
    wages = max(0.0, salary - health_per_month * 12)       # the premium comes out before tax
    federal = bracket_tax(max(0.0, wages - t["federal_deduction"]), t["federal"])
    state = bracket_tax(max(0.0, wages - t["state_deduction"]), t["state"])
    payroll = (min(wages, t["social_security_limit"]) * t["social_security"]
               + wages * t["medicare"]
               + max(0.0, wages - t["medicare_extra_over"]) * t["medicare_extra"]
               + salary * t["state_disability"])
    return federal + max(0.0, state - t["state_credit"]) + payroll


def monthly_take_home(salary: float, health: float = 0) -> float:
    return max(0.0, (salary - yearly_taxes(salary, health)) / 12 - health)


def make_budget(person: Person) -> Budget:
    rules = settings()["rules"]
    take_home = monthly_take_home(person.salary, person.health)
    landlord_limit = person.salary / 12 / rules["income_multiple"]
    living_limit = take_home * (1 - rules["keep_share"]) - person.bills - TYPICAL_UTILITIES
    highest = max(0, math.floor(min(landlord_limit, living_limit)))
    target = min(highest, math.floor(take_home * rules["target_share"]))
    savings = round(take_home * person.savings_share)
    return Budget(
        taxes=round(yearly_taxes(person.salary, person.health) / 12),
        take_home=round(take_home),
        bills=person.bills,
        target_rent=target,
        max_rent=highest,
        savings=savings,
        spending=round(take_home) - target - person.bills - TYPICAL_UTILITIES - savings,
    )


def salary_needed(rent: int, monthly: int, person: Person) -> int:
    """The lowest salary, to the nearest $500, that passes both rent rules for one home."""
    rules = settings()["rules"]
    salary = math.ceil(rent * rules["income_multiple"] * 12 / 500) * 500
    while (monthly_take_home(salary, person.health) * (1 - rules["keep_share"])
           < monthly + person.bills):
        salary += 500
    return salary
