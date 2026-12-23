# 06. Visualization system

## Rules

1. A chart is also a table. Every value is printed, so nothing depends on colour, hovering or eyesight.
2. Every chart names its unit, period and source through one shared frame, [ChartFrame](../../../src/components/ui/charts/ChartFrame.jsx).
3. The browser draws lengths. It adds nothing up.
4. Numbers do not count upwards on arrival.

| Kind of value | How it looks |
|---|---|
| Measured or recorded | Solid |
| Calculated | Solid, with the calculation and the method in the source line |
| Range known | A band from the lowest to the highest value the service gives |
| Range not known | A dashed line and the reason in words |
| Synthetic | "Demonstration data" in the chart itself |
| No record | The words "no record". No bar and no zero |
| Not loaded | The words "not loaded" |

## The charts

| Subject | Component | Used in |
|---|---|---|
| Scopes by period, by facility | [ScopeChart](../../../src/components/ui/charts/ScopeChart.jsx) | Command Center, periods |
| 95 % ranges | [RangeChart](../../../src/components/ui/charts/RangeChart.jsx) | Command Center, periods |
| Approval progress | [ProgressSegments](../../../src/components/ui/charts/ProgressSegments.jsx) | Command Center |
| Completeness by month | [CoverageTable](../../../src/views/platform/esg/command-center/CoverageTable.jsx) | Command Center |
| Energy bought, made and exported | [EnergyBalance](../../../src/views/platform/esg/reports/AccountingBlocks.jsx) | Period report |
| Scope 3 categories | [CategoryMap](../../../src/views/platform/esg/scope3/CategoryMap.jsx) | Command Center, supply chain |
| Map layers | Climate Atlas | See [07](07_CLIMATE_ATLAS_UI.md) |

Time is shown as rows, one for each period. The demonstration has two years. A line through two points would suggest a trend that the data does not contain.

## Not built, and why

| Asked for | State | What it needs |
|---|---|---|
| **Intensity** (emissions per tonne of product or per unit of revenue) | **Missing.** The service has no production quantities or turnover with a period, and the browser may not divide on its own | A field in the service with source and approval. Listed for a later phase in [16](16_PHASE_P04_HANDOFF.md) |
| **Factor history as a chart** | All versions with value, dates and state are a list in the factor details | Useful once a factor has more than two or three versions |
| **Change since the last period as a figure** | Both periods side by side, no difference printed | A field in the service |
| Hourly or live series | Not built | There are no live measurements in CarbonOS |
