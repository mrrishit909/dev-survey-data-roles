"""Steps 2-4: audit the Stack Overflow Developer Survey files, then ask who the data people are, what they use, what they are paid and where they are.

    ./venv/bin/python analyze.py   -> results/*.csv   (aggregates only; every cell under 30 respondents is left blank)

Method (everything is a count, a share or a median; no model is fitted):
* A "role" is the answer to DevType, the one job description the respondent picked as best fitting their current job (a single choice in both files: no cell holds two; roles
  do not overlap, and anyone who does data work on the side of another title is not counted). 2025 has Data engineer, AI/ML engineer, Data scientist and
  Data or business analyst; the 2024 file has one merged "Data scientist or machine learning specialist" box. "Any data role" = one of them. The comparison group is
  "Other developers": MainBranch = developer by profession and no data role ticked.
* Tools = the "worked with in the past year" multi-selects (languages, databases, platforms in 2025; the 2024 file also asks about libraries, which the 2025 file dropped). A share is
  tool users / group members who answered that question. Bundles and tool pairs only use people who answered the language, database and platform questions; a pair's lift =
  P(both) / (P(a) P(b)) (1 = independent), Jaccard = both / either.
* Pay = ConvertedCompYearly, Stack Overflow's own conversion of the respondent's reported yearly pay (CompTotal, in the currency they chose) to US dollars at market rates (nominal dollars,
  NOT adjusted for what a dollar buys locally, not net of tax). Pay sample: employed (2025: "Employed"; 2024: "Employed, full-time" alone), pay between $1,000 and $1,000,000
  (outside is dropped as typos and currency slips), medians only. Confidence intervals are the exact distribution-free interval for a median from the order statistics of a
  binomial(n, 1/2) (95% or more).
* Controlled pay = each person's pay divided by the median pay of ALL employed pay-reporters in the same country and the same years-of-work-experience band (cells with 30 or more);
  the role's index is the median of those ratios, so 1.00 means "paid like peers in the same country at the same experience". The experience bands: 0-2, 3-5, 6-9, 10-14, 15-19, 20+.
  Contractors are kept out of the pay sample (shown separately) so employment type is held fixed.
* There is no weight column in either file, so nothing here is weighted; the survey is a self-selected online sample (see selection.csv).
"""
import json
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R = HERE / "results"
MIN = 30
PRO = "I am a developer by profession"
CLOUD = ["Amazon Web Services (AWS)", "Microsoft Azure", "Google Cloud"]
TOOLS = {"language": ("LanguageHaveWorkedWith", ["Python", "SQL", "R", "Java", "Scala", "JavaScript", "Bash/Shell (all shells)", "C++"]),
         "database": ("DatabaseHaveWorkedWith", ["PostgreSQL", "Microsoft SQL Server", "MySQL", "BigQuery", "Databricks SQL", "Snowflake", "DuckDB"]),
         "platform": ("PlatformHaveWorkedWith", CLOUD + ["Docker", "Kubernetes"])}
LIBS = ["Pandas", "NumPy", "Scikit-Learn", "Torch/PyTorch", "TensorFlow", "Keras", "Hugging Face Transformers", "Apache Spark", "Apache Kafka", "Hadoop", "mlflow", "Tidyverse"]
ED = {2025: dict(emp="Employed", contractor="Independent contractor, freelancer, or self-employed",
                 roles=[("Data engineer", "Data engineer"), ("AI/ML engineer", "AI/ML engineer"), ("Data scientist", "Data scientist"), ("Data or business analyst", "Data or business analyst")]),
      2024: dict(emp="Employed, full-time", contractor="Independent contractor, freelancer, or self-employed",
                 roles=[("Data engineer", "Data engineer"), ("Data scientist or machine learning specialist", "Data scientist or ML specialist"), ("Data or business analyst", "Data or business analyst")])}
BANDS = [(0, 2, "0-2"), (3, 5, "3-5"), (6, 9, "6-9"), (10, 14, "10-14"), (15, 19, "15-19"), (20, 999, "20+")]


def band(x):
    for lo, hi, lab in BANDS:
        if lo <= x <= hi: return lab


def load(y):
    d = pd.read_csv(HERE / "data" / f"so{y}.csv", low_memory=False, encoding="utf-8-sig")
    return d


def has(d, col, name):
    return d[col].fillna("").str.split(";").apply(lambda l: name in l).to_numpy()


def groups(d, y):
    """name -> boolean mask. Roles first, then merged/any/other."""
    e = ED[y]; g = {lab: (d["DevType"] == k).to_numpy() for k, lab in e["roles"]}
    labs = [lab for _, lab in e["roles"]]
    if y == 2025: g["Data scientist or AI/ML engineer"] = g["Data scientist"] | g["AI/ML engineer"]
    g["Any data role"] = np.logical_or.reduce([g[l] for l in labs])
    g["Other developers"] = (d["MainBranch"] == PRO).to_numpy() & ~g["Any data role"]
    return g


def med_ci(v):
    """n, median, exact distribution-free 95%+ interval for the median (order statistics, binomial(n, 1/2))."""
    x = sorted(float(a) for a in v); n = len(x)
    med = x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2
    cum, k = 0, 0
    for i in range(n):                      # k = largest rank with P(Bin <= k-1) <= 1/40
        cum += comb(n, i)
        if 40 * cum <= 2 ** n: k = i + 1
        else: break
    k = max(k, 1)
    return n, med, x[k - 1], x[n - k]


def pay_frame(d, y):
    e = ED[y]; c = d["ConvertedCompYearly"]
    ok = c.between(1000, 1_000_000)
    d = d.assign(_pay=c.where(ok), _x=d["WorkExp"].apply(lambda v: band(v) if v == v else None))
    emp = (d["Employment"] == e["emp"]).to_numpy(); con = (d["Employment"] == e["contractor"]).to_numpy() & ok.to_numpy()
    s = emp & ok.to_numpy() & d["Country"].notna().to_numpy() & d["_x"].notna().to_numpy()      # pay sample with the controls present
    cells = d[s].groupby(["Country", "_x"])["_pay"].agg(_cn="count", _cm="median").reset_index()
    d = d.merge(cells, on=["Country", "_x"], how="left")                       # left merge keeps the row order
    d["_ratio"] = (d["_pay"] / d["_cm"]).where(s & (d["_cn"] >= MIN))
    return d, s, con, emp & ok.to_numpy()


def main():
    R.mkdir(exist_ok=True)
    D = {y: load(y) for y in (2025, 2024)}
    aud, roles, tools, pay, payc = [], [], [], [], []
    for y, d in D.items():
        G = groups(d, y); e = ED[y]
        has_dev = d["DevType"].notna().to_numpy()
        pf, s, con, empok = pay_frame(d, y)
        comp = d["ConvertedCompYearly"]
        vc = pf["_pay"][s].value_counts()            # pay piles up on round local-currency amounts: the most common value in the pay sample
        mv = float(vc[vc == vc.max()].index.min()); mp = pf[s & (pf["_pay"] == mv).to_numpy()].groupby(["Currency", "CompTotal"]).size().reset_index(name="n").sort_values(["n", "Currency", "CompTotal"], ascending=[False, True, True])
        mc = (mp["Currency"].iloc[0], mp["CompTotal"].iloc[0]); mp = mp["n"]; am = float(med_ci(pf["_pay"][G["Any data role"] & s])[1])
        for k, v in [("rows", len(d)), ("unique_ids", d["ResponseId"].nunique()), ("devtype_answered", int(has_dev.sum())), ("weight_columns", sum("weight" in c.lower() for c in d.columns)),
                     ("comp_reported", int(comp.notna().sum())), ("comp_outside_1k_1m", int((comp.notna() & ~comp.between(1000, 1_000_000)).sum())), ("comp_max", float(comp.max())), ("comp_min", float(comp.min())),
                     ("countries", int(d["Country"].nunique())), ("pay_sample_employed_with_controls", int(s.sum())), ("pay_sample_cells_ge30", int(pf["_ratio"].notna().sum())),
                     ("columns", len(d.columns)), ("pay_sample_modal_value", float(vc[vc == vc.max()].index.min())), ("pay_sample_modal_count", int(vc.max())),
                     ("pay_sample_modal_currency", mc[0]), ("pay_sample_modal_comptotal", float(mc[1])), ("pay_sample_modal_pairs_n", int(mp.iloc[0])),
                     ("pay_sample_any_median", am), ("pay_sample_n_at_any_median", int((pf["_pay"][s] == am).sum()))]:
            aud.append({"edition": y, "key": k, "value": v})
        # roles
        for name, m in G.items():
            n = int(m.sum())
            r = {"edition": y, "group": name, "n": n, "share_of_respondents": n / has_dev.sum(),
                 "share_employed": float((d["Employment"][m] == e["emp"]).mean()), "share_pro_dev": float((d["MainBranch"][m] == PRO).mean()),
                 "share_student": float(d["Employment"][m].fillna("").str.contains("Student").mean()), "share_pay_reported": float(d["ConvertedCompYearly"][m].notna().mean()), "share_country_missing": float(d["Country"][m].isna().mean())}
            roles.append(r)
        # tools
        names = list(G)
        if y == 2025:
            for kind, (col, lst) in TOOLS.items():
                ans = d[col].notna().to_numpy()
                for t in lst:
                    u = has(d, col, t)
                    for gname in names:
                        m = G[gname] & ans; n = int(m.sum())
                        if n >= MIN: tools.append({"edition": y, "kind": kind, "tool": t, "group": gname, "n_group": n, "n_tool": int((u & m).sum()), "share": float((u & m).sum() / n)})
        else:
            ans = d["MiscTechHaveWorkedWith"].notna().to_numpy()
            for t in LIBS:
                u = has(d, "MiscTechHaveWorkedWith", t)
                for gname in names:
                    m = G[gname] & ans; n = int(m.sum())
                    if n >= MIN: tools.append({"edition": y, "kind": "library", "tool": t, "group": gname, "n_group": n, "n_tool": int((u & m).sum()), "share": float((u & m).sum() / n)})
        # pay
        usm = (d["Country"] == "United States of America").to_numpy()
        for name, m in G.items():
            n, med, lo, hi = med_ci(pf["_pay"][m & s]) if (m & s).sum() else (0, np.nan, np.nan, np.nan)
            r = {"edition": y, "group": name, "n": n}
            if n >= MIN:
                r.update(median=med, ci_lo=lo, ci_hi=hi, p25=float(np.percentile(pf["_pay"][m & s], 25)), p75=float(np.percentile(pf["_pay"][m & s], 75)))
                rv = pf["_ratio"][m].dropna(); nr, rm, rlo, rhi = med_ci(rv)
                r.update(n_ratio=nr, ratio_median=rm, ratio_lo=rlo, ratio_hi=rhi)
                nu = int((m & empok & usm).sum()); r["us_n"] = nu if nu >= MIN else np.nan
                if nu >= MIN: r["us_median"] = med_ci(pf["_pay"][m & empok & usm])[1]
                nc = int((m & con).sum()); r["contractor_n"] = nc if nc >= MIN else np.nan
                if nc >= MIN: r["contractor_median"] = med_ci(pf["_pay"][m & con])[1]
            pay.append(r)
        if y == 2025:
            any_, oth = G["Any data role"] & s, G["Other developers"] & s
            for c in sorted(set(d["Country"][any_])):
                ma, mo = any_ & (d["Country"] == c).to_numpy(), oth & (d["Country"] == c).to_numpy()
                if ma.sum() >= MIN and mo.sum() >= MIN:
                    na, meda, lo, hi = med_ci(pf["_pay"][ma]); no, medo, _, _ = med_ci(pf["_pay"][mo])
                    payc.append({"country": c, "n_data": na, "median_data": meda, "ci_lo": lo, "ci_hi": hi, "n_other": no, "median_other": medo, "ratio": meda / medo})
    pd.DataFrame(aud).to_csv(R / "audit.csv", index=False)
    pd.DataFrame(roles).to_csv(R / "roles.csv", index=False)
    pd.DataFrame(tools).to_csv(R / "tools_role.csv", index=False)
    pd.DataFrame(pay).to_csv(R / "pay_role.csv", index=False)
    pd.DataFrame(payc).sort_values("n_data", ascending=False).to_csv(R / "pay_country.csv", index=False)

    # 2025 only: bundles, tool pairs, geography, selection
    d = D[2025]; G = groups(d, 2025); allq = d[["LanguageHaveWorkedWith", "DatabaseHaveWorkedWith", "PlatformHaveWorkedWith"]].notna().all(axis=1).to_numpy()
    py, sq, rr = has(d, "LanguageHaveWorkedWith", "Python"), has(d, "LanguageHaveWorkedWith", "SQL"), has(d, "LanguageHaveWorkedWith", "R")
    cl = np.logical_or.reduce([has(d, "PlatformHaveWorkedWith", c) for c in CLOUD]); bund = []
    for name, m0 in G.items():
        m = m0 & allq; n = int(m.sum())
        if n < MIN: continue
        row = {"group": name, "n": n}
        for k, v in {"python_and_sql": py & sq, "python_no_sql": py & ~sq, "sql_no_python": sq & ~py, "neither": ~py & ~sq, "python_sql_cloud": py & sq & cl, "any_cloud": cl, "python_and_r": py & rr}.items():
            row["n_" + k] = int((v & m).sum()); row[k] = float((v & m).sum() / n)
        bund.append(row)
    pd.DataFrame(bund).to_csv(R / "bundles.csv", index=False)
    m = G["Any data role"] & allq; N = int(m.sum()); use = {}
    for kind, (col, lst) in TOOLS.items():
        for t in lst: use[t] = has(d, col, t) & m
    pairs = []; ts = list(use)
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            na, nb, nab = int(use[a].sum()), int(use[b].sum()), int((use[a] & use[b]).sum())
            if min(na, nb, nab) >= MIN: pairs.append({"tool_a": a, "tool_b": b, "n_a": na, "n_b": nb, "n_both": nab, "n": N, "lift": nab * N / (na * nb), "jaccard": nab / (na + nb - nab)})
    P = pd.DataFrame(pairs); P["_k"] = P["lift"].round(6); P.sort_values(["_k", "tool_a", "tool_b"], ascending=[False, True, True]).drop(columns="_k").to_csv(R / "pairs.csv", index=False)
    # geography
    has_c = d["Country"].notna().to_numpy(); data = G["Any data role"] & has_c; Nall, Ndata = int(has_c.sum()), int(data.sum()); geo = []
    for c, n_all in d["Country"].value_counts().items():
        mc = (d["Country"] == c).to_numpy(); nd = int((mc & data).sum())
        if nd < MIN: continue
        row = {"country": c, "n_all": int(n_all), "n_data": nd, "share_of_all": n_all / Nall, "share_of_data": nd / Ndata, "data_share_in_country": nd / n_all}
        for lab in ("Data engineer", "AI/ML engineer", "Data scientist", "Data or business analyst"):
            k = int((mc & G[lab]).sum()); row["n_" + lab] = k if k >= MIN else np.nan
        geo.append(row)
    pd.DataFrame(geo).sort_values("n_data", ascending=False).to_csv(R / "geo.csv", index=False)
    # selection: who answered
    sel = []
    def add(k, v): sel.append({"key": k, "value": v})
    vc = d["Country"].value_counts()
    add("respondents", len(d)); add("with_country", Nall)
    add("data_share_with_country", Ndata / Nall)
    for c in vc.index[:5]: add("country_share_" + c, vc[c] / Nall)
    ages = d["Age"].dropna(); add("age_answered", len(ages)); add("age_18_34_share", float(ages.isin(["18-24 years old", "25-34 years old"]).mean())); add("age_55plus_share", float(ages.isin(["55-64 years old", "65 years or older"]).mean()))
    so = d["SOAccount"].dropna(); add("so_account_yes_share", float((so == "Yes").mean())); add("pro_dev_share", float((d["MainBranch"] == PRO).mean()))
    hd = d["DevType"].notna().to_numpy(); anyd = G["Any data role"]; us = (d["Country"] == "United States of America").to_numpy(); ind = (d["Country"] == "India").to_numpy()
    add("data_share_all", float(anyd[hd].mean())); add("data_share_excl_us", float(anyd[hd & ~us].mean())); add("data_share_excl_us_india", float(anyd[hd & ~us & ~ind].mean()))
    pro = (d["MainBranch"] == PRO).to_numpy(); add("data_share_pro_devs", float(anyd[hd & pro].mean())); add("data_share_us", float(anyd[hd & us].mean())); add("data_share_india", float(anyd[hd & ind].mean()))
    pd.DataFrame(sel).to_csv(R / "selection.csv", index=False)
    age = []
    for a in ["18-24 years old", "25-34 years old", "35-44 years old", "45-54 years old", "55-64 years old", "65 years or older"]:
        ma = (d["Age"] == a).to_numpy(); nd = int((ma & anyd).sum())
        age.append({"age": a, "n_all": int(ma.sum()), "share_all": float(ma.sum() / len(ages)), "n_data": nd if nd >= MIN else np.nan, "share_data": float(nd / (anyd & d["Age"].notna().to_numpy()).sum()) if nd >= MIN else np.nan})
    pd.DataFrame(age).to_csv(R / "age.csv", index=False)
    print("ok")


if __name__ == "__main__":
    main()
