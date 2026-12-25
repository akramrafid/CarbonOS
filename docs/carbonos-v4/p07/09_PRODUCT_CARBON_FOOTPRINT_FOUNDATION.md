# 09. Product footprint: a foundation

**This is no certified footprint. No conformity with ISO 14067 is claimed.** The page, the exports and every answer say so. No practitioner has checked it.

## What it does

One product, one facility, one reporting period.

| Part | Where it comes from |
|---|---|
| Emissions of the facility | **Only from the ledger**, by kind of activity. Nobody can type them |
| The product's share | A rule with numbers and a source: metered, mass, pieces, machine hours, or revenue with a reason |
| Materials, transport, outsourced work, waste | Quantity × factor with unit and source |
| Left out | Listed with a reason, in the result and in the export |

## When is the answer NOT CALCULABLE?

| Missing or wrong | Example |
|---|---|
| Output, unit or their source | Kilograms produced are not stated |
| A rule for sharing | "The product uses about half of the gas" without numbers |
| Shares that fit together | Products add up to more than the factory |
| Coverage | The ledger holds diesel, and no step takes it or gives a reason for leaving it out |
| Single counting | Electricity in two steps |
| Factor, its source, or the right unit | A factor per piece used for kilograms |
| Materials, for "cradle to gate" | Only the factory is entered |

**There is no equal split and no assumed quantity.** What the factory total leaves for the other products is shown, so that all products together never exceed it.

## Example (fictional)

Dyed knit fabric, 640,000 kg in 2025–26:

| Step | Rule | kg CO₂e | Part |
|---|---|---|---|
| Gas for steam and drying | Mass, 64 % of the site | 1,875,166 | 37.6 % |
| Electricity | Machine hours, 65 % | 682,885 | 13.7 % |
| Diesel and refrigerant | Machine hours, 65 % | 23,096 | 0.5 % |
| Cotton yarn | Quantity × factor | 2,132,800 | 42.8 % |
| Dyes and auxiliaries | Quantity × claim of the supplier | 271,920 | 5.5 % |
| Yarn by road | Quantity × factor | 2,559 | 0.1 % |
| **Together** | | **4,988,426** | |

**7.79442 kg CO₂e per kg.** Factors of 2,135,359 kg of it are marked "not checked". Uncertainty: "not stated", because the inputs do not state it. [JSON](evidence/exports/footprint.json), [CSV](evidence/exports/footprint.csv).

## What is missing for a real product footprint

- A study with goal, scope, functional unit and rules for the product category.
- Use and end of life. The page offers "cradle to gate" and "gate to gate".
- Emissions of gas and power supply before the factory, unless entered as a step.
- Fossil, biogenic and land-use emissions apart from each other.
- Real production registers.
- A critical review by an outside practitioner.
