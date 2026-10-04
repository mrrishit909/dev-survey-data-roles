# Who does data work, and does it pay?

Who calls themselves a data engineer, AI/ML engineer, data scientist or analyst in the Stack Overflow Annual Developer Survey, what they work with, how those tools go together, what they are paid once country and experience are held fixed, and where they are. Five questions:
- how many respondents hold each data role, and who answers a developers' survey as an analyst;
- which languages, databases, cloud platforms and (in 2024) libraries mark each role, against other developers;
- how the tools co-occur: the Python and SQL bundle, and which pairs travel together;
- whether the data roles are paid more, raw and like for like (same country, same years of experience, same employment type);
- where the data respondents are, and what a self-selected online survey does and does not say.

The questions follow DataCamp's "Data Science and MLOps Landscape in Industry" (roles and skills, geography), with the Stack Overflow survey as the data and static charts instead of a map. The page with the results and the charts is the build log:

Build log: https://mrrishit909.github.io/projects/dev-survey-data-roles/

## Data

Stack Overflow, Annual Developer Survey 2025 (49,191 respondents) and 2024 (65,437), https://survey.stackoverflow.co/ . The survey site's own catalogue links the response CSVs in the public repository https://github.com/StackExchange/Survey (`packages/archive/<year>/results.csv`); no login is needed (the direct zip links the survey site used to carry now give 404). Licence: Open Database Licence (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/ , as stated by the survey site. Cite: Stack Overflow, "Stack Overflow Annual Developer Survey 2025" and "2024". The two files are 300 MB together and are fetched by `download.py` (checksums in `results/pull.json`), not committed; the repo holds only aggregate tables, and every cell with fewer than 30 respondents is blank.

```
./venv/bin/pip install pandas numpy matplotlib certifi      # in a venv
./venv/bin/python download.py    # data/*  (300 MB)
./venv/bin/python analyze.py     # results/*   (under a minute)
./venv/bin/python check.py       # under a minute, plain Python
./venv/bin/python charts.py
```

## Steps

1. **Download** the two response files with their checksums.
2. **Audit.** Rows, duplicate ids (none), weight columns (none), pay reported and implausible pay (outside $1,000 to $1,000,000: 770 rows in 2025, 586 in 2024), the share of blank countries, and the way each year's job question is built (one choice, and different boxes).
3. **Roles and tools.** A role is the job description a respondent picked as best fitting (data engineer, AI/ML engineer, data scientist, data or business analyst; 2024: one merged data-scientist box); the comparison group is developers by profession with none of those. Shares of the 20 languages, databases and platforms (2025) and 12 libraries (2024) by role, among those who answered the question; the Python and SQL bundles; all tool pairs with 30 or more respondents, with lift and Jaccard.
4. **Pay.** Median yearly pay in dollars (Stack Overflow's `ConvertedCompYearly`: the pay the respondent reported, converted to US dollars at market rates, not adjusted for local purchasing power, not net of tax) of employees (18,868 in 2025 with country and experience), with exact distribution-free 95% intervals for the median. Like for like: each person's pay divided by the median of everyone in the same country and the same years-of-experience band (cells with 30 or more), and the median of those ratios by role. Contractors are kept out and shown separately.
5. **Geography and selection.** Data respondents by country (30 or more), their share of each country's respondents, the age and Stack Overflow account mix, and how much dropping the biggest countries changes the data-role share.
6. **Check.** `check.py` streams the two CSVs with the csv module and recomputes every table in plain Python (no pandas, numpy or scipy; medians, percentiles and the binomial interval written by hand): 2,328 numbers, to a relative tolerance of 1e-9.
7. **Charts.**

## Results

- **How many.** 2,372 of the 43,680 people who named their job in the 2025 survey (5.4%) chose a data role: 770 data engineers (1.8%), 677 AI/ML engineers (1.5%), 574 data scientists (1.3%) and 351 analysts (0.8%). In 2024, with one merged box for data scientists and ML specialists, the share was 4.5%; the two forms do not list the same boxes (2025 has AI/ML engineer and applied scientist and splits the merged data-scientist box), so the two years are not like for like.
- **Who answers.** Only 32% of the analysts call themselves developers by profession, against 63% of data scientists, 83% of data engineers and 86% of AI/ML engineers: this is a developers' survey, so the analysts who answer it are the code-writing minority.
- **Tools by role.** Python is near-universal in the three technical roles (91% of data engineers, 94% of AI/ML engineers, 90% of data scientists) and 76% of analysts, against 53% of other developers; R marks the data scientists (41% against 3%); SQL is highest for data engineers (82%) and analysts (76%); SQL Server is the analysts' database (55%); the warehouse names (Snowflake 23%, Databricks 23%, BigQuery 25% of data engineers) are rare among other developers (4%, 2% and 6%); JavaScript is the other developers' (70% against 42% of data roles).
- **Libraries (2024).** The 2024 file (the 2025 file dropped the question) also asks about libraries: 82% of data scientists and ML specialists use pandas, 75% scikit-learn, 57% PyTorch and 44% TensorFlow, while data engineers lean on Spark (42%) and Kafka (24%); other developers use pandas at 19% and Spark at 4%.
- **The bundle.** 75% of data-role respondents work with both Python and SQL against 41% of other developers; with a cloud (AWS, Azure or Google Cloud) as well it is 63% against 31%. AI/ML engineers are the Python-without-SQL group (30%), analysts the SQL-without-Python one (13%, against 3% of data engineers), and 36% of data scientists use Python and R together (3% of other developers). Among data roles the pairs that travel together furthest above chance are Java and Scala (lift 2.7), BigQuery and Google Cloud (2.3) and Scala and Databricks SQL (2.3).
- **Pay, raw.** Raw, the median data-role employee earns $81,210 a year and the median of other developers is $81,210, the same to the dollar; by role it runs from $58,187 for analysts to $92,812 for AI/ML engineers. Read the tie as 'about the same', not as parity: pay piles up on round local-currency amounts, 222 people in the pay sample are paid exactly $81,210, and the most common figure, $69,609 (277 people), is exactly 60,000 in European Euros at the survey's conversion rate.
- **Pay, like for like.** Compared with peers in the same country and the same years of experience, data roles together are paid 1.07 times the peer median (95% interval 1.04 to 1.11): AI/ML engineers 1.31 (1.18 to 1.36), data engineers 1.08, data scientists 1.03 (the interval 0.97 to 1.12 includes 1), analysts 0.72 (0.64 to 0.79). The 2024 file shows a similar pattern: data scientists and ML specialists 1.15, data engineers 1.04, analysts 0.79.
- **Pay, by country.** In the United States alone the median employee data scientist earns $138,000, data engineer $150,000, AI/ML engineer $189,500 and analyst $100,000, against $155,000 for other developers. Country by country, data roles' median pay against other developers' runs from 0.80 (Ukraine) to 1.13 (France) in the 9 countries with 30 or more of each; in 8 of them the other developers' median lies inside the data roles' interval, so most of the gaps are within the noise.
- **Where.** Data-role respondents are 22.6% from the United States, 8.7% from India, 7.0% from Germany and 5.9% from the United Kingdom, close to those countries' shares of all respondents (20.4%, 7.2%, 8.5% and 5.8%). Inside the ten biggest countries a data role is 4.4% (Germany) to 6.7% (Ukraine) of respondents against 5.4% overall: the geography of the data roles in this survey is the geography of the survey. Only 13 countries have 30 or more data-role respondents.
- **Who is in the sample.** No weights come with either file (0 weight columns), so everything is unweighted and the sample is whoever chose to answer: 52% are aged 18 to 34, 81% of those who answered have a Stack Overflow account, 76% are developers by profession and 20% of those naming a country are American. Dropping the United States moves the data-role share from 5.43% to 5.33%, so it is not an American artefact, but it is still the share of this sample, not of any workforce. In 2025, 28% of other developers and 20% of data roles left the country blank (2024: 10% and 2%), and 58% of data roles against 54% of other developers gave a pay figure.

## Not done, and caveats

- The two groups are not built alike: a data role is anyone who chose the title (students and academics included, and only a third of the analysts are professional developers), while 'other developers' are professionals only, so the raw tool and pay comparisons are partly professionals against a mixed group. The like-for-like pay index is less affected, since its peers are all employees in the same cell.
- A self-selected online survey with no weights: the shares are shares of respondents, not of any population of developers or data workers, and there is no external benchmark here to reweight to. Respondents with no country or no pay are not random (see the last result above).
- The job question is a single choice, so people who do data work under another title (full-stack or back-end developers, academics, applied scientists, DBAs) are not counted as data roles: 41% of other developers use both Python and SQL.
- The role boxes differ between 2024 and 2025 (the 2024 data-scientist box is merged with ML), so 2024 and 2025 are compared only as patterns, not as a trend.
- `ConvertedCompYearly` is self-reported pay converted at one set of market rates: not purchasing-power adjusted (so country gaps mix pay levels with exchange rates and living costs), not net of tax, and it depends on what each respondent counted as pay. Pay outside $1,000 to $1,000,000 is dropped as implausible (typos, currency slips), though some of it may be real. 2025 "Employed" does not separate full from part time (2024 does: full-time only is used there).
- The like-for-like index controls for country and years of experience (six bands) and holds employment type fixed by leaving contractors out. It does not control for seniority beyond experience, company size, industry, education or gender, the cell medians include the role's own members, and it describes association, not what a role causes.
- Tool shares count people who "worked with" a tool in the past year, not how much; library questions exist only in the 2024 file. Tool pair lift ignores that roles differ, so some pairs reflect which role uses them.
- Countries and pay cells with fewer than 30 respondents are suppressed, so the geography covers 13 countries and the pay-by-country table 9. There is no map: the DataCamp list item names Plotly, and this repo keeps to static charts.
- Nothing from the data is committed, only aggregates. The aggregate tables in `results/` are offered under the ODbL 1.0 as well: contains information from the Stack Overflow Developer Survey, made available under the ODbL.
