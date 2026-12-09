# The DAX in this report

DAX is the formula language of Power BI. Illustrative data.

Two kinds of formula are used. A **calculated column** gives one value for every row (here, every price request). A **measure** gives one total for whatever is on screen after filtering.

The limits (30% margin and so on) are not typed into the formulas. They come from `data/rules.csv`.

## Calculated columns on the Requests table

### ChosenCost

The highest of the part's cost records. This is the cost the report uses unless someone checks it.

```dax
ChosenCost =
MAXX ( FILTER ( Costs, Costs[PartNo] = Requests[PartNo] ), Costs[UnitCost] )
```

### AverageCost

The part's average cost record.

```dax
AverageCost =
MAXX ( FILTER ( Costs, Costs[PartNo] = Requests[PartNo] && Costs[CostType] = "Average" ), Costs[UnitCost] )
```

### LatestCost

The cost of the part's latest purchase.

```dax
LatestCost =
MAXX ( FILTER ( Costs, Costs[PartNo] = Requests[PartNo] && Costs[CostType] = "Latest purchase" ), Costs[UnitCost] )
```

### AreaListPrice

The list price for this part in this market area.

```dax
AreaListPrice =
LOOKUPVALUE ( ListPrices[AreaListPrice], ListPrices[PartNo], Requests[PartNo], ListPrices[MarketArea], Requests[MarketArea] )
```

### SuggestedPrice

A price typed back by a product manager for this part and area, if there is one.

```dax
SuggestedPrice =
LOOKUPVALUE ( SuggestedPrices[SuggestedPrice], SuggestedPrices[PartNo], Requests[PartNo], SuggestedPrices[MarketArea], Requests[MarketArea] )
```

### UsualSoldPrice

The average price this part sold for in the last 24 months.

```dax
UsualSoldPrice =
VAR AsOf = MAX ( Rules[AsOfDate] )
VAR PartSales =
    FILTER ( Sales, Sales[PartNo] = Requests[PartNo] && Sales[SaleDate] > EDATE ( AsOf, -24 ) && Sales[SaleDate] <= AsOf )
RETURN
    AVERAGEX ( PartSales, Sales[UnitPrice] )
```

### MonthsSold

In how many of the last 12 months the part was sold. `+ 0` shows 0 instead of a blank.

```dax
MonthsSold =
VAR AsOf = MAX ( Rules[AsOfDate] )
VAR Recent =
    FILTER ( Sales, Sales[PartNo] = Requests[PartNo] && Sales[SaleDate] > EDATE ( AsOf, -12 ) && Sales[SaleDate] <= AsOf )
RETURN
    COUNTROWS ( DISTINCT ( SELECTCOLUMNS ( Recent, "Month", Sales[SaleMonth] ) ) ) + 0
```

### CustomerOrders

How many sales lines this customer has in the last 24 months.

```dax
CustomerOrders =
VAR AsOf = MAX ( Rules[AsOfDate] )
RETURN
    COUNTROWS (
        FILTER ( Sales, Sales[CustomerID] = Requests[CustomerID] && Sales[SaleDate] > EDATE ( AsOf, -24 ) && Sales[SaleDate] <= AsOf )
    ) + 0
```

### Margin

Margin on the requested price, using the highest cost.

```dax
Margin =
DIVIDE ( Requests[RequestedPrice] - Requests[ChosenCost], Requests[RequestedPrice] )
```

### MarginAtAverage

The same margin, using the average cost instead.

```dax
MarginAtAverage =
DIVIDE ( Requests[RequestedPrice] - Requests[AverageCost], Requests[RequestedPrice] )
```

### VsList

How far the price is above (+) or below (-) the area list price.

```dax
VsList =
DIVIDE ( Requests[RequestedPrice], Requests[AreaListPrice] ) - 1
```

### VsHistory

How far the price is from the usual sold price. Blank when there are no past sales.

```dax
VsHistory =
IF ( NOT ISBLANK ( Requests[UsualSoldPrice] ), DIVIDE ( Requests[RequestedPrice], Requests[UsualSoldPrice] ) - 1 )
```

### LowMargin

Flag 1: margin is under the standard.

```dax
LowMargin =
Requests[Margin] < MAX ( Rules[MarginStandard] )
```

### FarFromList

Flag 2: too far from the list price, either way. `ABS` ignores the plus or minus sign.

```dax
FarFromList =
ABS ( Requests[VsList] ) > MAX ( Rules[ListGap] )
```

### FarFromHistory

Flag 3: too far from what the part usually sells for.

```dax
FarFromHistory =
NOT ISBLANK ( Requests[VsHistory] ) && ABS ( Requests[VsHistory] ) > MAX ( Rules[HistoryGap] )
```

### CostJumped

Flag 4: the latest cost is well above the average cost.

```dax
CostJumped =
DIVIDE ( Requests[LatestCost], Requests[AverageCost] ) - 1 > MAX ( Rules[CostJump] )
```

### ThinHistory

Flag 5: too few months with sales to trust the history.

```dax
ThinHistory =
Requests[MonthsSold] < MAX ( Rules[MinMonthsSold] )
```

### FlagCount

Adds the five flags. TRUE counts as 1.

```dax
FlagCount =
Requests[LowMargin] + Requests[FarFromList] + Requests[FarFromHistory] + Requests[CostJumped] + Requests[ThinHistory]
```

### NextStep

What a person should look at first. `SWITCH ( TRUE (), ...)` takes the first line that is true, so the order matters.

```dax
NextStep =
VAR PriceProblem = Requests[LowMargin] || Requests[FarFromList] || Requests[FarFromHistory]
RETURN
    SWITCH (
        TRUE (),
        Requests[FlagCount] = 0, "Nothing to check",
        Requests[LowMargin] && Requests[MarginAtAverage] >= MAX ( Rules[MarginStandard] ), "1. Check the cost used",
        PriceProblem && Requests[CustomerOrders] >= MAX ( Rules[RegularOrders] ), "2. Review the customer",
        PriceProblem, "3. Question the price",
        "4. Check the data"
    )
```

## Measures

### Price requests (Requests table)

Counts the requests.

```dax
Price requests = COUNTROWS ( Requests )
```

### Flagged requests (Requests table)

Counts requests with at least one flag.

```dax
Flagged requests = CALCULATE ( COUNTROWS ( Requests ), Requests[FlagCount] > 0 ) + 0
```

### Below margin standard (Requests table)

Counts requests with the low-margin flag.

```dax
Below margin standard = CALCULATE ( COUNTROWS ( Requests ), Requests[LowMargin] = TRUE () ) + 0
```

### Cost to check (Requests table)

Counts requests where the margin problem goes away at average cost.

```dax
Cost to check = CALCULATE ( COUNTROWS ( Requests ), Requests[NextStep] = "1. Check the cost used" ) + 0
```

### Lowest requested price (Requests table)

For the chart: the lowest price asked for the selected part.

```dax
Lowest requested price = MIN ( Requests[RequestedPrice] )
```

### Average sold price (Sales table)

Average price of the sales lines in view.

```dax
Average sold price = AVERAGE ( Sales[UnitPrice] )
```

### Sales lines (Sales table)

Counts sales lines, shown as Orders.

```dax
Sales lines = COUNTROWS ( Sales )
```

### Units sold (Sales table)

Adds up the quantity.

```dax
Units sold = SUM ( Sales[Quantity] )
```

### Sales value (Sales table)

Quantity times price for each line, then added up.

```dax
Sales value = SUMX ( Sales, Sales[Quantity] * Sales[UnitPrice] )
```

### Last sale (Sales table)

The most recent sale date.

```dax
Last sale = MAX ( Sales[SaleDate] )
```

### Cost used (Costs table)

For the chart: the highest cost record.

```dax
Cost used = MAX ( Costs[UnitCost] )
```

### Average cost record (Costs table)

For the chart: the average cost record.

```dax
Average cost record = CALCULATE ( MAX ( Costs[UnitCost] ), Costs[CostType] = "Average" )
```
