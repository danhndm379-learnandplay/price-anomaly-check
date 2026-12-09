"""Makes the made-up data for the price check demo (Illustrative data).

Same seed, same files. Some price requests are planted with a known problem and
written to data/answer_key.json, so the report can be checked against them.
"""

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
AS_OF = date(2026, 6, 30)

# Example settings only. The report reads them from data/rules.csv.
RULES = {
    "AsOfDate": AS_OF.isoformat(),
    "MarginStandard": 0.30,   # margin below this is flagged
    "ListGap": 0.25,          # this far above or below the area list price
    "HistoryGap": 0.20,       # this far from the usual sold price
    "CostJump": 0.20,         # latest cost this far above the average cost
    "MinMonthsSold": 3,       # fewer months with sales in the last 12 is "thin"
    "RegularOrders": 10,      # sales lines in 24 months that make a regular customer
}

AREAS = ["North", "South", "East", "West"]
PART_TYPES = ["Conveyor roller", "Pump seal kit", "Drive belt", "Bearing unit",
              "Control valve", "Pressure sensor", "Gearbox", "Impeller",
              "Coupling", "Motor mount"]
WORDS_A = ["Arbo", "Bexa", "Cindro", "Delvo", "Ersa", "Fyno", "Garda", "Hollo",
           "Ixel", "Jorva", "Kembi", "Lorro", "Mivra", "Nolta", "Ostra", "Pravo"]
WORDS_B = ["Quarry", "Foods", "Paper", "Cement", "Water", "Timber", "Freight", "Glass"]


def money(value):
    return round(value, 2)


def day_in_month(rng, months_back):
    """A day in the month that is `months_back` months before the report month (0 = June 2026)."""
    index = AS_OF.year * 12 + (AS_OF.month - 1) - months_back
    return date(index // 12, index % 12 + 1, rng.randint(1, 28))


def write(name, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    rng = random.Random(11)
    DATA.mkdir(exist_ok=True)

    parts = [{"PartNo": f"DP-{1001 + i}",
              "PartName": f"{PART_TYPES[i % len(PART_TYPES)]} {chr(65 + i // len(PART_TYPES))}",
              "Category": PART_TYPES[i % len(PART_TYPES)]} for i in range(60)]
    part_numbers = [p["PartNo"] for p in parts]

    names = rng.sample([f"{a} {b}" for a in WORDS_A for b in WORDS_B], 40)
    customers = [{"CustomerID": f"C{i + 1:03d}", "Customer": names[i],
                  "MarketArea": AREAS[i % 4],
                  "CustomerSince": 2016 + rng.randint(0, 6) if i < 28 else 2026}
                 for i in range(40)]
    regular = [c for c in customers[:28]]
    newcomers = [c for c in customers[28:]]

    # Planted groups, by part. Each part appears in one group only.
    wrong_cost = part_numbers[0:6]      # one unusual, expensive latest purchase
    thin = part_numbers[6:12]           # almost no recent sales

    base_cost, area_list, costs, list_prices = {}, {}, [], []
    for part in part_numbers:
        cost = rng.uniform(80, 900)
        base_cost[part] = cost
        latest = cost * (1.35 if part in wrong_cost else rng.uniform(0.97, 1.04))
        for cost_type, value, when in [
                ("Standard", cost * rng.uniform(0.99, 1.01), date(2026, 1, 1)),
                ("Average", cost, date(2026, 6, 1)),
                ("Latest purchase", latest, day_in_month(rng, 1))]:
            costs.append({"PartNo": part, "CostType": cost_type,
                          "UnitCost": money(value), "CostDate": when.isoformat()})
        global_list = cost * 1.80
        for area in AREAS:
            area_list[part, area] = money(global_list * rng.uniform(0.97, 1.03))
            list_prices.append({"PartNo": part, "MarketArea": area,
                                "GlobalListPrice": money(global_list),
                                "AreaListPrice": area_list[part, area]})

    sales = []

    def add_sale(part, customer, months_back):
        price = area_list[part, customer["MarketArea"]] * rng.uniform(0.91, 0.99)
        sales.append({"SaleID": f"S{len(sales) + 1:05d}",
                      "SaleDate": day_in_month(rng, months_back).isoformat(),
                      "PartNo": part, "CustomerID": customer["CustomerID"],
                      "Quantity": rng.randint(1, 12), "UnitPrice": money(price)})

    for part in part_numbers:
        for months_back in range(24):
            if part in thin and months_back < 12 and months_back not in (4, 9):
                continue
            for _ in range(rng.randint(1, 3)):
                add_sale(part, rng.choice(regular), months_back)
    for customer in newcomers:                       # a new customer has one small order
        add_sale(rng.choice(part_numbers[12:]), customer, 0)

    quotes = []
    for number in range(1, 321):
        part, customer = rng.choice(part_numbers), rng.choice(customers)
        price = area_list[part, customer["MarketArea"]] * rng.uniform(0.88, 1.08)
        quotes.append({"QuoteID": f"Q{number:04d}",
                       "QuoteDate": day_in_month(rng, rng.randint(0, 17)).isoformat(),
                       "PartNo": part, "CustomerID": customer["CustomerID"],
                       "Quantity": rng.randint(1, 15), "QuotedPrice": money(price),
                       "Outcome": "Won" if price < area_list[part, customer["MarketArea"]] else "Lost"})

    # The queue of prices waiting to be checked.
    normal_parts = part_numbers[12:]
    plan = ([("wrong cost used", part, rng.choice(regular), 0.95) for part in wrong_cost]
            + [("thin history", part, rng.choice(regular), 0.95) for part in thin]
            + [("low price, regular customer", rng.choice(normal_parts), rng.choice(regular), 0.69)
               for _ in range(9)]
            + [("low price, new customer", rng.choice(normal_parts), rng.choice(newcomers), 0.68)
               for _ in range(7)]
            + [("high price, new customer", rng.choice(normal_parts), rng.choice(newcomers), 1.36)
               for _ in range(4)]
            + [("nothing wrong", rng.choice(normal_parts), rng.choice(customers), None)
               for _ in range(88)])
    rng.shuffle(plan)

    expected_step = {
        "wrong cost used": "1. Check the cost used",
        "low price, regular customer": "2. Review the customer",
        "low price, new customer": "3. Question the price",
        "high price, new customer": "3. Question the price",
        "thin history": "4. Check the data",
        "nothing wrong": "Nothing to check",
    }
    requests, answers = [], {}
    for number, (group, part, customer, factor) in enumerate(plan, start=1):
        area = customer["MarketArea"]
        factor = factor if factor else rng.uniform(0.92, 0.99)
        request_id = f"R-{number:03d}"
        requests.append({"RequestID": request_id,
                         "RequestDate": (AS_OF - timedelta(days=rng.randint(0, 20))).isoformat(),
                         "PartNo": part, "CustomerID": customer["CustomerID"], "MarketArea": area,
                         "Quantity": rng.randint(1, 20),
                         "RequestedPrice": money(area_list[part, area] * factor)})
        answers[request_id] = {"planted": group, "NextStep": expected_step[group]}

    # Prices a product manager typed back for some flagged requests (one per part and area).
    suggested, seen = [], set()
    for row in requests:
        key = (row["PartNo"], row["MarketArea"])
        if answers[row["RequestID"]]["planted"].startswith("low price") and key not in seen:
            seen.add(key)
            suggested.append({"PartNo": key[0], "MarketArea": key[1],
                              "SuggestedPrice": money(area_list[key] * 0.86),
                              "Note": "Example entry"})

    # Dirty rows on purpose: exact repeats and lines with no price. Power Query removes them.
    repeats = [dict(row) for row in rng.sample(sales, 15)]
    blanks = [dict(row, SaleID=f"S9{i:04d}", UnitPrice="") for i, row in enumerate(rng.sample(sales, 9))]
    dirty = sales + repeats + blanks
    rng.shuffle(dirty)

    write("parts.csv", parts)
    write("customers.csv", customers)
    write("costs.csv", costs)
    write("list_prices.csv", list_prices)
    write("sales.csv", dirty)
    write("quotes.csv", quotes)
    write("requests.csv", requests)
    write("suggested_prices.csv", suggested)
    write("rules.csv", [RULES])
    (DATA / "answer_key.json").write_text(json.dumps(
        {"sales_rows_in_file": len(dirty), "sales_rows_after_cleaning": len(sales),
         "requests": answers}, indent=1) + "\n", encoding="utf-8")

    print(f"parts {len(parts)}, customers {len(customers)}, requests {len(requests)}, "
          f"sales rows {len(dirty)} ({len(sales)} after cleaning), quotes {len(quotes)}, "
          f"suggested prices {len(suggested)}")


if __name__ == "__main__":
    main()
