# 10. Prices and what-if calculations

> The program delivers **no price**. No free source with a clear licence could be read, so the page says "unavailable" until a person enters an observation.

## Sources looked at

| Source | Result |
|---|---|
| World Bank, State and Trends of Carbon Pricing | The data page could not be read by an automatic reader. Not opened by another way |
| Paid data services | Not bought: not allowed |
| Pages of exchanges and brokers | Not read automatically: no permission |

## An observation

A person enters: programme, kind, vintage, basis, day, price with currency and unit, name of the source, its address, and why the figure may be kept here. A second person accepts it. The address is stored as text, and **the program never opens it**.

- Prices for a kilogram, a tonne, a thousand or a million tonnes or a US short ton are brought to one tonne. An exchange rate is entered with its own source and day.
- Different programmes, kinds, vintages, bases and currencies are **never** in one line or one average.
- The page shows lowest, middle and highest, the number of observations and their days. `live` is always `false`.

## What-if calculation

| | |
|---|---|
| Name in every answer | `SCENARIO_NOT_EXPECTED_EARNINGS` |
| Inputs | Quantity, share delivered, price, fee, cost for each unit, yearly cost, first cost, years, interest rate. All are typed by a person. The price is an assumption or comes from one accepted observation, and the answer says which |
| Result | Today's value, value for each year, the price at which nothing is left over |
| Sensitivity | One input at a time, lower and higher. It shows which assumption matters most |
| Effect elsewhere | None. It changes no project, unit or report |

It is not an expected income and no advice. The page says so beside the result.

## Not built

Trading, orders, payment, a live feed, a forecast of prices.
