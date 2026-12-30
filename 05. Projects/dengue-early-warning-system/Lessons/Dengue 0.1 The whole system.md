---
lesson: "0.1"
stage: 0
status: done
date: 2026-12-30
tags: [dengue-rebuild]
---

## In one sentence
Every week, the system forecasts dengue cases for 25 districts, 4, 6 and 8 weeks ahead, and says Normal, Watch or Warning.

## The idea
Clean-up campaigns take weeks to organise, so a health officer needs an early warning. The model finds patterns in almost 20 years of weeks, like guessing Friday traffic because you have seen many Fridays.

**The order:** collect, clean table, 41 features, Ridge model, alert, database, API, dashboard.

**Example: Colombo, forecast made in the week of 15 June 2026, for the week of 13 July**

| Step | Value |
|---|---|
| Newest case count we can use | 507 (week of 1 June, because cases arrive 2 weeks late) |
| Rain in the last 8 known weeks | 587.6 mm |
| Usual level for that time of year | about 236 cases |
| Forecast | about 464 cases, likely range 234 to 1,784 |
| Alert lines | Watch 254, Warning 654, so the level is Watch |
| What really happened | 1,330 cases, so it should have been Warning |

## Viva questions
- **Who uses it, and for what?** A district health officer, to decide whether to start dengue control early.
- **Why can we not use this week's case count?** It has not arrived on the forecast day. Using it is data leakage.
- **Why was the Colombo forecast too low?** The newest count was 6 weeks older than the target week, and an epidemic was growing fast.
- **Is the system useful if it misses outbreaks?** Yes, with limits. In the final test its average error was about 24% lower than the best simple method, and it caught 35 of 52 outbreaks.
- **Does rain cause the cases?** Our model does not prove that. Rain is only a clue.

## Links
- Next: [[Dengue 0.2 Set up the project folder]]
- [[Dengue Rebuild - Home]]
- [[Dengue Rebuild - Glossary]]
- Related: [[Machine Learning Pipeline]], [[Regression]], [[03.03 Data Leakage]]

## My own words

