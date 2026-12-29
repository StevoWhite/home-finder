# Home Finder

Type in a salary and Home Finder works out what rent you can really afford, then ranks homes that fit you and tells you why.

![Home Finder showing homes ranked for a $75,000 salary](docs/homes.png)

I built it because I'm planning a move to a new city, and rental sites only sort by rent. Rent isn't the question. The question is what's left after taxes, bills and savings, and how long it takes to save the cash to move in.

## What it does

- **Budget:** turns a yearly salary into monthly take-home pay, a target rent, a highest rent and a savings amount.
- **Matching:** scores each home on its full monthly cost, area, transit and your must-haves, and explains the score.
- **Moving in:** adds up the first month, deposit and fees, and counts the months of saving it takes to get there.
- **Salary needed:** shows the lowest salary that would make a home affordable.
- **Scam checks:** looks for a price far below similar homes, a copied photo, no address, or a request for money before a viewing. Two signs mark a listing as a possible scam.
- **Memory:** keeps saved homes and price history in SQLite, and points out price drops.

![One home, with its full monthly cost, cash to move in and reasons](docs/home.png)

## Run it

You need Python 3.11 or newer. There is nothing else to install.

| To do this | Windows | Command line |
|---|---|---|
| Open the app | Double-click `Run Home Finder.bat` | `python -m homefinder` |
| Print matches for a salary | | `python -m homefinder --salary 75000` |
| Use your own homes | | `python -m homefinder --listings my-homes.csv` |
| Run the tests | | `python -m unittest` |

The page runs on your own computer. Nothing you type is sent anywhere.

The listings, prices and pictures that come with it are made up. To use real homes, fill in a copy of `listings.csv`.

## The rules

| Rule | Why |
|---|---|
| Rent is at most a third of gross monthly pay | Landlords usually ask for income of 3 times the rent |
| Aim for 40% of take-home pay or less | Leaves room for the rest of life |
| At least 30% of take-home is left after rent and every bill | A home that takes everything isn't affordable |
| 20% goes to savings, unless you change it | It also pays for the next move |

Every number is in `settings.toml`, so the rules can change without touching the code.

## The math

**Take-home pay** is a piecewise function. Each slice of income between two bracket edges is taxed at its own rate, across federal, state and payroll tables, after deductions and the pre-tax health premium. With salary $s$, rate $r_i$ and monthly premium $h$:

```math
T(s) = \frac{s - \sum_i r_i \cdot \text{slice}_i(s)}{12} - h
```

**The rent limit** is two constraints, and the stricter one wins. The first is what a landlord will accept. The second is what's left to live on after bills $B$ and utilities $U$:

```math
R_{max} = \min\left(\frac{s}{36},\; 0.7\,T - B - U\right)
```

**The match score** is a weighted sum. The budget part falls as a home's full monthly cost $C$ gets close to the limit:

```math
\text{score} = 55\,(1 - 0.3\,p) + \text{area} + \text{transit} + \text{wants}, \qquad p = \text{clamp}\left(\frac{C / (R_{max} + U) - 0.6}{0.4},\, 0,\, 1\right)
```

**Salary needed** runs the model backwards. It searches upward in steps of 500 dollars for the lowest salary that passes both constraints. A search is used because the tax function has corners, so there is no single formula to invert.

## How it works

```
listings.csv -> listings.py -> match.py -> server.py -> web page
                check rows     budget.py   JSON API
                               trust.py    store.py (SQLite)
```

| File | Job |
|---|---|
| `models.py` | The shapes of data the other files share |
| `budget.py` | Federal, state and payroll tax, take-home pay and rent limits |
| `match.py` | Scores and ranks homes, and writes the reasons |
| `trust.py` | Finds warning signs in a listing |
| `listings.py` | Reads the CSV and explains any row it leaves out |
| `store.py` | Saved homes and price history |
| `server.py` | A small local web server and JSON API |

To follow one home through the code, start at `find_homes()` in `match.py`, then read `judge()`.

## How I built it

The idea, the rules and the priorities are mine. They come from planning a real move: what a landlord will ask for, what has to be left at the end of the month, how much to save, and when a listing is too good to be true.

I directed AI coding tools to turn those rules into code, the way a lead hands a clear spec to a developer. They wrote much of the Python and JavaScript. I decided what the app should do and where the lines sit, and 38 automated tests check that it follows them. I also set up an AI agent that searches real listings on a schedule and checks them against the same rules.

## Design choices

**The strictest rule wins.** Each check gives a result from great fit to possible scam, and `max()` keeps the worst one. A beautiful home that breaks the budget is still over budget.

**One warning sign isn't proof.** A low price can be honest luck. Two signs together are a pattern, so scams are flagged at two, and they stay visible so people learn what one looks like.

**Python decides and the page only draws.** Every number comes from one place, so the command line and the web page can't disagree.

**Tax results are tested against published schedules.** The tests compare the math with the 2026 IRS and California tables.

## Limits

- Taxes are estimates for one person in California in 2026, with the standard deduction and wages only.
- Homes come from a CSV file. The app doesn't read rental sites by itself.
- Scam checks catch common patterns, not every fake. See a place in person before paying anything.

This is a planning tool, not financial advice.
