# 07. Test of the flags: data and division, fixed before the first run

Written before any rule was run on these data. The limits are those of [05](05_VERIFICATION_PLAN.md).

## Data

| | Set 1 | Set 2 |
|---|---|---|
| Name | ElectricityLoadDiagrams20112014, A. Trindade, 2015, [doi 10.24432/C58C86](https://doi.org/10.24432/C58C86) | Steel Industry Energy Consumption, V E, Shin, Cho, 2021, [doi 10.24432/C52G8C](https://doi.org/10.24432/C52G8C) |
| Licence, as stated by the publisher | CC BY 4.0 | CC BY 4.0 |
| Content | 370 real connections in Portugal, kW for each 15 minutes, 2011 to 2014 | One real steel works in South Korea, kWh |
| Known traps, stated by the publisher | Zeros before a client existed; one hour of zeros in March and one doubled hour in October when the clocks change | No time zone stated |

Neither file is copied into this repository. **None of these connections lies in Bangladesh, and nobody recorded real faults in them.**

## Division

| Part | Used for |
|---|---|
| **A-old**: clients with an even number, 2012 and 2013 | Choosing the rules and their numbers. May be run as often as needed |
| **A-new**: the same clients, 2014 | Judged **once** |
| **B-new**: clients with an odd number, 2014 (with 2013 as their past) | Judged **once**. Never seen before |
| **Steel**: the whole of set 2 | Judged **once**, reported beside the others |

A client takes part if it has at least 1 kW on average and no more than 1 % zeros in the years that are used. The hours when the clocks change are left out.

## What is measured

| | |
|---|---|
| False flags | Flags for each meter and week on the **unchanged** data. Nobody knows whether some of them are true, so all of them count as false. This makes the figure worse, never better |
| Found faults | Planted at random times, one in each copy: 4 hours 50 % too high, 4 hours 50 % too low, 8 hours standstill at zero, night use raised by 50 % of the usual day, a slow rise of 1 % a day |
| Delay | From the start of the fault to the end of the hour in which it is flagged |
| Missing readings | The same with 5 % and with 20 % of the readings taken out |

Binding limits: at most **1** false flag for each meter and week, and at least **90 %** of the planted faults of 50 % and more for 4 hours found. If the one run on unseen data misses a limit, the result stays as it is, and the rule is switched off or marked "experimental".
