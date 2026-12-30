---
lesson: "0.4a"
stage: 0
status: done
date: 2026-12-30
tags: [dengue-rebuild]
---

## In one sentence
I opened the real weekly table with pandas and checked its size, columns, types and dates before using it.

## The idea
Look at a new dataset like a new book: the cover, the number of pages and the contents list first. This finds problems before they are hidden inside a model.

One row is one district in one week: 25 districts x 1,042 weeks = 26,050 rows. The columns are cases, weather, population and flags.

`data/finished/weekly.csv` is a copy for practice. In Stage 2, I build my own table and compare the two.

## Code
`explore/first_look.py`
```python
import pandas as pd

WEEKLY_FILE = "data/finished/weekly.csv" #stores the file path

weekly = pd.read_csv(WEEKLY_FILE, parse_dates=["week_start", "week_end"])

print("Rows and columns:", weekly.shape)
print("Column names:", list(weekly.columns))

small = weekly[["district", "week_start", "cases", "rain_mm"]]
print(small.head())
print(small.dtypes)

print("Districts:", weekly["district"].nunique())
print("First week:", weekly["week_start"].min())
print("Last week:", weekly["week_start"].max())
print("Highest cases in one week:", weekly["cases"].max())
```

`tests/test_first_look.py`
```python
import pandas as pd

WEEKLY_FILE = "data/finished/weekly.csv"

def test_weekly_file_has_the_expected_size():
    weekly = pd.read_csv(WEEKLY_FILE, parse_dates=["week_start"])

    assert len(weekly) == 26050
    assert weekly["district"].nunique() == 25
    assert weekly["week_start"].min() == pd.Timestamp("2006-12-23")
```

`requirements.txt`
```text
numpy==2.5.4
pandas==3.1.0
pytest==9.2.0
```

## Line by line
| Line | What it does | Why we need it |
|---|---|---|
| `import pandas as pd` | Brings in pandas with a short name | Python alone has no simple table tool |
| `pd.read_csv(..., parse_dates=[...])` | Opens the file and makes dates real dates | Text dates cannot do date maths |
| `weekly.shape` | Rows, then columns | Shows the size |
| `weekly[["district", ...]]` | Chooses several columns. Two pairs of brackets | 18 columns do not fit on the screen |
| `small.head()` | The first 5 rows | To see real values |
| `small.dtypes` | The type of each column | To check that dates are dates and numbers are numbers |
| `weekly["district"].nunique()` | Counts the different values | There must be 25 |
| `.min()` and `.max()` | Smallest and largest value | First week, last week, highest count |
| `assert len(weekly) == 26050` | Stops with an error if it is not true | Finds a half-copied file |

## Run and test
- `python explore/first_look.py`: 26,050 rows, 18 columns, 25 districts, weeks from 2006-12-23 to 2026-12-07. The highest count is 2,631.
- `python -m pytest`: 1 passed.

## Viva questions
- **What is one row in your table?** One district in one week.
- **Why use `parse_dates`?** Without it, dates stay as text, and "4 weeks later" cannot be calculated.
- **Why fix package versions?** So another person gets the same result.
- **Where does the table come from?** Case reports, Open-Meteo weather and census population, joined by `build_weekly.py`.
- **Is 2,631 cases in one week a mistake?** It is believable. It is Gampaha in July 2017, during the epidemic.

## Links
- Before: [[Dengue 0.3 The dengue problem]]
- Next: [[Dengue 0.4b Choose rows, sort and group]]
- [[Dengue Rebuild - Home]]
- Related: [[Pandas]], [[Exploratory Data Analysis]], [[03.06 Unit Testing with pytest]]

## My own words

