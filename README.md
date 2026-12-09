# Price check before approval (Power BI)

**Illustrative data.** Every part, customer, price and cost here is made up.

![Price check queue](screenshots/price-check-queue.jpg)

## Problem

Before a product manager approves a price for a spare part, someone has to ask: is the margin high enough, is the price normal for this part, and is the cost behind it even right? The answers sit in cost records, price lists, past sales and past quotes. Checking them one request at a time is slow.

## Data

Made by `make_data.py` (same result every run):

| File | What it holds |
|---|---|
| `requests.csv` | 120 prices waiting for approval |
| `parts.csv` | 60 spare parts |
| `customers.csv` | 40 customers in four market areas |
| `costs.csv` | three cost records per part: standard, average, latest purchase |
| `list_prices.csv` | global and market area list prices |
| `sales.csv` | 24 months of sales, with some repeated and priceless rows on purpose |
| `quotes.csv` | 320 past quotes |
| `suggested_prices.csv` | prices typed back by a product manager |
| `rules.csv` | the limits used by the flags (example settings) |

## Method

1. **Power Query** loads the files and cleans the sales: repeated rows and rows with no price are removed (2,805 rows become 2,781).
2. **Model**: parts and customers are linked to the sales, quotes, costs and requests.
3. **DAX** works out each request and raises up to five flags:
   - margin under 30%
   - more than 25% above or below the market area list price
   - more than 20% from the usual sold price
   - latest cost more than 20% above the average cost
   - sold in fewer than 3 of the last 12 months
4. **Next step**: each flagged request gets one thing to look at first.
   1. Check the cost used: the margin is only low because the highest cost record was picked.
   2. Review the customer: a regular buyer, so the history may justify the price.
   3. Question the price.
   4. Check the data: the cost jumped or there is little sales history.
5. **Two report pages**: a queue of requests, and one part's costs, prices, quotes and buyers.

Every formula is explained in [DAX.md](DAX.md).

![Part check](screenshots/price-check-part.jpg)

## Checks

| What was checked | How | Result |
|---|---|---|
| Cleaning | rows left in the model against the number expected | 2,781 of 2,805 |
| Planted problems | each request has a known answer, set when the data is made | 120 of 120 |
| DAX results | 12 values per request exported from the Power BI model and compared with a separate Python calculation | 1,440 of 1,440 match |
| The check itself | one value changed on purpose | the check failed, as it should |

`python check_report.py` runs 1,562 checks with 0 failures.

## Result

Of 120 requests, 88 have nothing to check and 32 are flagged: 6 to check the cost, 9 to review the customer, 11 to question the price and 6 to check the data.

The report does not approve or reject anything. A person decides.

## How to run

1. Download `powerbi/PriceCheck.pbix` and open it in Power BI Desktop (free). The data is already inside.
2. To refresh the data, copy the `data` folder to `C:\Users\Public\price-anomaly-check\data`, or change the `DataFolder` parameter (Home, Transform data, Edit parameters).
3. To rebuild the data and run the checks (needs Python with pandas):

```
python make_data.py
python check_report.py
```

`powerbi/PriceCheck.pbip` is the same report saved as text files, so the model and the DAX can be read on GitHub.

## Limits

- Made-up data and example limits. Planted problems show the rules do what they say, not that real prices behave this way.
- The usual sold price is a simple average across all customers and areas, not weighted by quantity.
- Past quotes are shown but not used by any flag.
- A suggested price is typed into a file and loaded at refresh. The report does not write anything back.
- The report date is fixed in `rules.csv`.

## AI statement

At work, as a trainee, I helped improve a Power BI price-check tool. An AI assistant helped with the DAX, and a lot of the work was my own, because the assistants of early 2025 were not very good at it. I did not set the flagging rules or build the whole tool.

For this public demo, I described the checks a person makes, and an AI assistant built the made-up data, the model, the DAX, the report, the checks and this write-up. The demo is new work and holds nothing from any employer.
