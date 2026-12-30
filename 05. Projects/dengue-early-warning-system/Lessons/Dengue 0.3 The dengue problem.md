---
lesson: "0.3"
stage: 0
status: done
date: 2026-12-30
tags: [dengue-rebuild]
---

## In one sentence
A district health officer must decide weeks early whether to start dengue control, so we forecast cases 4, 6 and 8 weeks ahead and say honestly what we cannot do.

## The idea
Start with the person and their decision, not with the model.

**Why early warning is possible:** rain, standing water, mosquitoes, bites, sick people, reports. Most studies put this delay at about 4 to 12 weeks. For the next few weeks, recent cases are a stronger guide than weather.

| Framing question | Answer |
|---|---|
| One example | One district in one week |
| Target | Cases 4 weeks later (also 6 and 8) |
| Kind of answer | A number, so regression |
| Allowed clues | Only what was known on the forecast day |
| Success | Average error, and outbreaks caught |
| Must beat | A simple baseline |

**We must not claim:** that rain is proven as the cause, that this is an official forecast, that it replaces the officer, or that it shows risk inside a district.

**Example:** two very wet weeks in Colombo (127.7 mm and 132.1 mm) came 9 and 8 weeks before the week of 13 July 2026, which had 1,330 cases. This fits the delay, but it does not prove a cause.

## Viva questions
- **Regression or classification?** Regression. A rule turns the number into an alert level afterwards.
- **Why 4 to 8 weeks?** Control work takes weeks to organise and to have an effect.
- **Why compare each district with itself?** In 2025, Colombo had 12,306 cases and Mullaitivu had 61. The same number means different things.
- **Why do we need a baseline?** An error means nothing alone. It must be compared with a simple method.
- **Give one functional and one non-functional requirement.** Show an alert for each of 25 districts. Work well on a phone.

## Links
- Before: [[Dengue 0.2 Set up the project folder]]
- Next: [[Dengue 0.4a First look at the data with pandas]]
- [[Dengue Rebuild - Home]]
- Related: [[Regression]], [[Classification]], [[Supervised Learning]], [[00.03 Dengue Transmission and the Mosquito Life Cycle]], [[09.04 Responsible AI in Health]]

## My own words

