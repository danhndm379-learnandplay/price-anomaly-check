"""Checks the Power BI report against a second, separate calculation (Illustrative data).

1. Works out every request again in Python, straight from the CSV files.
2. Checks the planted problems get the expected next step.
3. If results/model_results.csv exists (the values exported from the Power BI
   model), compares it with the Python answers, value by value.
"""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data"
MODEL_FILE = HERE / "results" / "model_results.csv"
FLAGS = ["LowMargin", "FarFromList", "FarFromHistory", "CostJumped", "ThinHistory"]


def calculate():
    rules = pd.read_csv(DATA / "rules.csv").iloc[0]
    as_of = pd.Timestamp(rules["AsOfDate"])
    costs = pd.read_csv(DATA / "costs.csv")
    prices = pd.read_csv(DATA / "list_prices.csv")

    sales = pd.read_csv(DATA / "sales.csv", parse_dates=["SaleDate"])
    sales = sales.drop_duplicates(subset="SaleID")
    sales = sales[sales["UnitPrice"] > 0]

    last_24 = sales[(sales["SaleDate"] > as_of - pd.DateOffset(months=24)) & (sales["SaleDate"] <= as_of)]
    last_12 = last_24[last_24["SaleDate"] > as_of - pd.DateOffset(months=12)]
    usual = last_24.groupby("PartNo")["UnitPrice"].mean()
    months_sold = last_12.groupby("PartNo")["SaleDate"].apply(lambda d: d.dt.to_period("M").nunique())
    orders = last_24.groupby("CustomerID").size()
    cost = costs.pivot(index="PartNo", columns="CostType", values="UnitCost")
    area_list = prices.set_index(["PartNo", "MarketArea"])["AreaListPrice"]

    rows = []
    for r in pd.read_csv(DATA / "requests.csv").itertuples():
        price, part = r.RequestedPrice, r.PartNo
        chosen = cost.loc[part].max()
        average = cost.loc[part, "Average"]
        margin = (price - chosen) / price
        vs_list = price / area_list[part, r.MarketArea] - 1
        vs_history = price / usual[part] - 1 if part in usual else None
        flag = {
            "LowMargin": margin < rules["MarginStandard"],
            "FarFromList": abs(vs_list) > rules["ListGap"],
            "FarFromHistory": vs_history is not None and abs(vs_history) > rules["HistoryGap"],
            "CostJumped": cost.loc[part, "Latest purchase"] / average - 1 > rules["CostJump"],
            "ThinHistory": months_sold.get(part, 0) < rules["MinMonthsSold"],
        }
        price_problem = flag["LowMargin"] or flag["FarFromList"] or flag["FarFromHistory"]
        customer_orders = int(orders.get(r.CustomerID, 0))
        if not any(flag.values()):
            step = "Nothing to check"
        elif flag["LowMargin"] and (price - average) / price >= rules["MarginStandard"]:
            step = "1. Check the cost used"
        elif price_problem and customer_orders >= rules["RegularOrders"]:
            step = "2. Review the customer"
        elif price_problem:
            step = "3. Question the price"
        else:
            step = "4. Check the data"
        rows.append({"RequestID": r.RequestID, "ChosenCost": chosen, "Margin": margin,
                     "VsList": vs_list, "VsHistory": vs_history,
                     "CustomerOrders": customer_orders, **flag,
                     "FlagCount": sum(flag.values()), "NextStep": step})
    return pd.DataFrame(rows).set_index("RequestID"), len(sales)


def main():
    failures = []
    checks = 0

    def check(name, ok):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(name)

    expected, sales_rows = calculate()
    key = json.loads((DATA / "answer_key.json").read_text(encoding="utf-8"))

    check("sales rows after cleaning", sales_rows == key["sales_rows_after_cleaning"])
    for request_id, answer in key["requests"].items():
        check(f"{request_id} planted '{answer['planted']}'",
              expected.loc[request_id, "NextStep"] == answer["NextStep"])
    print(f"Planted answers: {len(key['requests'])} requests")

    if MODEL_FILE.exists():
        model = pd.read_csv(MODEL_FILE).set_index("RequestID")
        check("same requests in the model", sorted(model.index) == sorted(expected.index))
        compared = 0
        for column in expected.columns:
            for request_id, want in expected[column].items():
                got = model.loc[request_id, column]
                if pd.isna(want):
                    ok = pd.isna(got)
                elif column in FLAGS:
                    ok = str(got).lower() == str(bool(want)).lower()
                elif column == "NextStep":
                    ok = got == want
                else:
                    ok = abs(float(got) - float(want)) < 0.0001
                check(f"{request_id} {column}: report {got}, Python {want}", ok)
                compared += 1
        print(f"Power BI values compared with Python: {compared}")
    else:
        print("results/model_results.csv not found, so the Power BI values were not compared")

    print()
    print(expected["NextStep"].value_counts().sort_index().to_string())
    for flag in FLAGS:
        print(f"{flag}: {int(expected[flag].sum())}")
    print(f"\n{checks} checks, {len(failures)} failures")
    for line in failures[:20]:
        print("FAIL", line)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
