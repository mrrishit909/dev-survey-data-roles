"""Step 5: the independent recount. Streams the two survey CSVs with the csv module and recomputes EVERY table in results/ with plain loops
(no pandas / numpy / scipy), then compares number by number (counts exact, everything else relative tolerance 1e-9).

    ./venv/bin/python check.py   -> "check.py: N recomputed numbers agree with results/"

Differences from analyze.py on purpose: rows are held as small tuples, medians / percentiles are written out by hand, the exact median interval uses a running binomial
coefficient instead of math.comb, and tables are matched by key rather than by order (the order of the pairs table is checked against its stated sort rule).
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).parent
R = HERE / "results"
csv.field_size_limit(10 ** 8)
PRO = "I am a developer by profession"
CLOUD = ["Amazon Web Services (AWS)", "Microsoft Azure", "Google Cloud"]
TOOLS = {"language": ("LanguageHaveWorkedWith", ["Python", "SQL", "R", "Java", "Scala", "JavaScript", "Bash/Shell (all shells)", "C++"]),
         "database": ("DatabaseHaveWorkedWith", ["PostgreSQL", "Microsoft SQL Server", "MySQL", "BigQuery", "Databricks SQL", "Snowflake", "DuckDB"]),
         "platform": ("PlatformHaveWorkedWith", CLOUD + ["Docker", "Kubernetes"])}
LIBS = ["Pandas", "NumPy", "Scikit-Learn", "Torch/PyTorch", "TensorFlow", "Keras", "Hugging Face Transformers", "Apache Spark", "Apache Kafka", "Hadoop", "mlflow", "Tidyverse"]
ROLES = {2025: [("Data engineer", "Data engineer"), ("AI/ML engineer", "AI/ML engineer"), ("Data scientist", "Data scientist"), ("Data or business analyst", "Data or business analyst")],
         2024: [("Data engineer", "Data engineer"), ("Data scientist or machine learning specialist", "Data scientist or ML specialist"), ("Data or business analyst", "Data or business analyst")]}
EMP = {2025: "Employed", 2024: "Employed, full-time"}
CONTRACTOR = "Independent contractor, freelancer, or self-employed"
US = "United States of America"
N = [0]
BAD = []


def agree(label, got, want, exact=False):
    N[0] += 1
    if want in ("", None):
        ok = got is None
    elif got is None:
        ok = False
    elif exact:
        ok = float(got) == float(want)
    else:
        w, g = float(want), float(got)
        ok = abs(g - w) <= 1e-9 * max(abs(w), abs(g), 1e-300)
    if not ok:
        BAD.append(f"{label}: recomputed {got!r} vs results {want!r}")


def rows_of(name, y):
    """stream the file; keep only the few fields used, so memory stays small"""
    out = []
    with open(HERE / "data" / name, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh); head = rd.fieldnames
        for r in rd:
            r = {k: ("" if v == "NA" else v) for k, v in r.items()}           # the file writes a missing answer as NA
            out.append(dict(dev=r["DevType"], main=r["MainBranch"], emp=r["Employment"], country=r["Country"], age=r["Age"], so=r.get("SOAccount", ""), comp=num(r["ConvertedCompYearly"]),
                            wexp=num(r["WorkExp"]), L=r["LanguageHaveWorkedWith"], D=r["DatabaseHaveWorkedWith"], P=r["PlatformHaveWorkedWith"], M=r["MiscTechHaveWorkedWith"] if y == 2024 else "", id=r["ResponseId"], cur=r["Currency"], ct=num(r["CompTotal"])))
    return out, head


def num(s):
    return float(s) if s not in ("", None) else None


def band(x):
    if x is None: return None
    for lo, hi, lab in ((0, 2, "0-2"), (3, 5, "3-5"), (6, 9, "6-9"), (10, 14, "10-14"), (15, 19, "15-19"), (20, 10 ** 6, "20+")):
        if lo <= x <= hi: return lab


def median(x):
    x = sorted(x); n = len(x)
    return x[(n - 1) // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2


def quantile(x, q):
    x = sorted(x); pos = (len(x) - 1) * q; i = int(pos); f = pos - i
    return x[i] if i + 1 >= len(x) else x[i] + (x[i + 1] - x[i]) * f


def interval(x):
    """exact distribution-free interval for the median: the k-th smallest and k-th largest, k the largest rank whose binomial tail is at most 1/40."""
    x = sorted(x); n = len(x); c, tot, k, i = 1, 0, 1, 0
    while i < n:
        tot += c
        if 40 * tot > 2 ** n: break
        k = i + 1; c = c * (n - i) // (i + 1); i += 1
    return x[k - 1], x[n - k]


def read_csv(name):
    with open(R / name, newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    pulled = {}
    for y in (2025, 2024):
        rows, head = rows_of(f"so{y}.csv", y)
        pulled[y] = (rows, head)
    for y, (rows, head) in pulled.items():
        e_emp = EMP[y]; labs = [l for _, l in ROLES[y]]; keyof = {k: l for k, l in ROLES[y]}
        # group membership per row
        for r in rows:
            g = set()
            if r["dev"] in keyof: g.add(keyof[r["dev"]]); g.add("Any data role")
            if y == 2025 and r["dev"] in ("Data scientist", "AI/ML engineer"): g.add("Data scientist or AI/ML engineer")
            if r["main"] == PRO and "Any data role" not in g: g.add("Other developers")
            r["g"] = g
            c = r["comp"]; r["ok"] = c is not None and 1000 <= c <= 1_000_000
            r["empf"] = r["emp"] == e_emp; r["con"] = r["emp"] == CONTRACTOR and r["ok"]
            r["band"] = band(r["wexp"]); r["s"] = r["empf"] and r["ok"] and r["country"] != "" and r["band"] is not None
        groups = labs + (["Data scientist or AI/ML engineer"] if y == 2025 else []) + ["Any data role", "Other developers"]
        # audit
        aud = {(a["edition"], a["key"]): a["value"] for a in read_csv("audit.csv")}
        A = lambda k, v: agree(f"audit {y} {k}", v, aud[(str(y), k)], True)
        A("rows", len(rows)); A("unique_ids", len({r["id"] for r in rows})); A("devtype_answered", sum(1 for r in rows if r["dev"] != ""))
        A("weight_columns", sum(1 for h in head if "weight" in h.lower())); A("comp_reported", sum(1 for r in rows if r["comp"] is not None))
        A("comp_outside_1k_1m", sum(1 for r in rows if r["comp"] is not None and not r["ok"])); A("comp_max", max(r["comp"] for r in rows if r["comp"] is not None)); A("comp_min", min(r["comp"] for r in rows if r["comp"] is not None))
        A("countries", len({r["country"] for r in rows if r["country"] != ""})); A("pay_sample_employed_with_controls", sum(1 for r in rows if r["s"])); A("columns", len(head) + 0)
        tally = {}
        for r in rows:
            if r["s"]: tally[r["comp"]] = tally.get(r["comp"], 0) + 1
        top = max(tally.values()); A("pay_sample_modal_count", top); A("pay_sample_modal_value", min(v for v, n in tally.items() if n == top))
        mv = min(v for v, n in tally.items() if n == top); pairs = {}
        for r in rows:
            if r["s"] and r["comp"] == mv: pairs[(r["cur"], r["ct"])] = pairs.get((r["cur"], r["ct"]), 0) + 1
        best = sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))[0]
        agree(f"audit {y} modal currency", 1 if best[0][0] == aud[(str(y), "pay_sample_modal_currency")] else 0, 1, True); A("pay_sample_modal_comptotal", best[0][1]); A("pay_sample_modal_pairs_n", best[1])
        anyv = sorted(r["comp"] for r in rows if r["s"] and "Any data role" in r["g"]); am = anyv[len(anyv) // 2] if len(anyv) % 2 else (anyv[len(anyv) // 2 - 1] + anyv[len(anyv) // 2]) / 2
        A("pay_sample_any_median", am); A("pay_sample_n_at_any_median", tally.get(am, 0))
        cells = {}
        for r in rows:
            if r["s"]: cells.setdefault((r["country"], r["band"]), []).append(r["comp"])
        med = {k: median(v) for k, v in cells.items() if len(v) >= 30}
        for r in rows:
            r["ratio"] = r["comp"] / med[(r["country"], r["band"])] if r["s"] and (r["country"], r["band"]) in med else None
        A("pay_sample_cells_ge30", sum(1 for r in rows if r["ratio"] is not None))
        # roles
        have = sum(1 for r in rows if r["dev"] != "")
        for t in read_csv("roles.csv"):
            if t["edition"] != str(y): continue
            m = [r for r in rows if t["group"] in r["g"]]; n = len(m); lab = f"roles {y} {t['group']}"
            agree(lab + " n", n, t["n"], True); agree(lab + " share", n / have, t["share_of_respondents"])
            agree(lab + " emp", sum(r["empf"] for r in m) / n, t["share_employed"]); agree(lab + " pro", sum(r["main"] == PRO for r in m) / n, t["share_pro_dev"])
            agree(lab + " student", sum("Student" in r["emp"] for r in m) / n, t["share_student"]); agree(lab + " pay", sum(r["comp"] is not None for r in m) / n, t["share_pay_reported"])
            agree(lab + " nocountry", sum(r["country"] == "" for r in m) / n, t["share_country_missing"])
        # pay by role
        for t in read_csv("pay_role.csv"):
            if t["edition"] != str(y): continue
            g = t["group"]; lab = f"pay {y} {g}"; m = [r for r in rows if g in r["g"]]
            v = [r["comp"] for r in m if r["s"]]; agree(lab + " n", len(v), t["n"], True)
            assert len(v) >= 30
            lo, hi = interval(v); agree(lab + " median", median(v), t["median"]); agree(lab + " lo", lo, t["ci_lo"]); agree(lab + " hi", hi, t["ci_hi"])
            agree(lab + " p25", quantile(v, .25), t["p25"]); agree(lab + " p75", quantile(v, .75), t["p75"])
            q = [r["ratio"] for r in m if r["ratio"] is not None]; lo, hi = interval(q)
            agree(lab + " nratio", len(q), t["n_ratio"], True); agree(lab + " ratio", median(q), t["ratio_median"]); agree(lab + " rlo", lo, t["ratio_lo"]); agree(lab + " rhi", hi, t["ratio_hi"])
            us = [r["comp"] for r in m if r["empf"] and r["ok"] and r["country"] == US]
            agree(lab + " us_n", len(us) if len(us) >= 30 else None, t["us_n"], True); agree(lab + " us_med", median(us) if len(us) >= 30 else None, t["us_median"])
            co = [r["comp"] for r in m if r["con"]]
            agree(lab + " con_n", len(co) if len(co) >= 30 else None, t["contractor_n"], True); agree(lab + " con_med", median(co) if len(co) >= 30 else None, t["contractor_median"])
        # tools
        tr = [t for t in read_csv("tools_role.csv") if t["edition"] == str(y)]
        seen = set()
        for t in tr:
            col = {"language": "L", "database": "D", "platform": "P", "library": "M"}[t["kind"]]
            m = [r for r in rows if t["group"] in r["g"] and r[col] != ""]
            use = sum(1 for r in m if t["tool"] in r[col].split(";")); lab = f"tool {y} {t['tool']} {t['group']}"
            agree(lab + " n", len(m), t["n_group"], True); agree(lab + " use", use, t["n_tool"], True); agree(lab + " share", use / len(m), t["share"]); seen.add((t["tool"], t["group"]))
        lists = [(k, tl) for k, (c, tl) in TOOLS.items()] if y == 2025 else [("library", LIBS)]
        expect = 0
        for kind, tl in lists:
            col = {"language": "L", "database": "D", "platform": "P", "library": "M"}[kind]
            for tool in tl:
                for g in groups:
                    if sum(1 for r in rows if g in r["g"] and r[col] != "") >= 30: expect += 1; assert (tool, g) in seen, (tool, g)
        agree(f"tools {y} row count", len(tr), expect, True)
    # 2025 only
    rows = pulled[2025][0]
    allq = [r for r in rows if r["L"] != "" and r["D"] != "" and r["P"] != ""]
    for t in read_csv("bundles.csv"):
        m = [r for r in allq if t["group"] in r["g"]]; n = len(m); lab = "bundle " + t["group"]; agree(lab + " n", n, t["n"], True)
        flags = {}
        for r in m:
            L = r["L"].split(";"); P = r["P"].split(";"); py, sq, rr = "Python" in L, "SQL" in L, "R" in L; cl = any(c in P for c in CLOUD)
            for k, v in (("python_and_sql", py and sq), ("python_no_sql", py and not sq), ("sql_no_python", sq and not py), ("neither", not py and not sq), ("python_sql_cloud", py and sq and cl), ("any_cloud", cl), ("python_and_r", py and rr)):
                flags[k] = flags.get(k, 0) + (1 if v else 0)
        for k, c in flags.items(): agree(f"{lab} {k} n", c, t["n_" + k], True); agree(f"{lab} {k}", c / n, t[k])
    assert sum(1 for r in allq if "Any data role" in r["g"]) >= 30
    # pairs
    m = [r for r in allq if "Any data role" in r["g"]]; Nm = len(m); sets = []
    for r in m:
        sets.append(set(r["L"].split(";")) | set(r["D"].split(";")) | set(r["P"].split(";")))
    names = [tool for k, (c, tl) in TOOLS.items() for tool in tl]; cnt = {tool: sum(1 for s in sets if tool in s) for tool in names}; exp = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ab = sum(1 for s in sets if a in s and b in s)
            if min(cnt[a], cnt[b], ab) >= 30: exp.append((a, b, cnt[a], cnt[b], ab, ab * Nm / (cnt[a] * cnt[b]), ab / (cnt[a] + cnt[b] - ab)))
    got = read_csv("pairs.csv"); agree("pairs count", len(got), len(exp), True)
    gotk = {(t["tool_a"], t["tool_b"]): t for t in got}
    for a, b, na, nb, ab, lift, jac in exp:
        t = gotk[(a, b)]; lab = f"pair {a}|{b}"
        agree(lab + " na", na, t["n_a"], True); agree(lab + " nb", nb, t["n_b"], True); agree(lab + " both", ab, t["n_both"], True); agree(lab + " N", Nm, t["n"], True)
        agree(lab + " lift", lift, t["lift"]); agree(lab + " jac", jac, t["jaccard"])
    order = sorted(exp, key=lambda z: (-round(z[5], 6), z[0], z[1]))
    agree("pairs order", 1 if [(t["tool_a"], t["tool_b"]) for t in got] == [(z[0], z[1]) for z in order] else 0, 1, True)
    # geography
    withc = [r for r in rows if r["country"] != ""]; Nall = len(withc); Nd = sum(1 for r in withc if "Any data role" in r["g"])
    allc, dc, rc = {}, {}, {}
    for r in withc:
        allc[r["country"]] = allc.get(r["country"], 0) + 1
        if "Any data role" in r["g"]: dc[r["country"]] = dc.get(r["country"], 0) + 1
        for lab in ("Data engineer", "AI/ML engineer", "Data scientist", "Data or business analyst"):
            if lab in r["g"]: rc[(r["country"], lab)] = rc.get((r["country"], lab), 0) + 1
    geo = {t["country"]: t for t in read_csv("geo.csv")}
    want = [c for c in allc if dc.get(c, 0) >= 30]; agree("geo rows", len(geo), len(want), True)
    for c in want:
        t = geo[c]; lab = "geo " + c
        agree(lab + " all", allc[c], t["n_all"], True); agree(lab + " data", dc[c], t["n_data"], True); agree(lab + " sa", allc[c] / Nall, t["share_of_all"]); agree(lab + " sd", dc[c] / Nd, t["share_of_data"]); agree(lab + " in", dc[c] / allc[c], t["data_share_in_country"])
        for rl in ("Data engineer", "AI/ML engineer", "Data scientist", "Data or business analyst"):
            k = rc.get((c, rl), 0); agree(f"{lab} {rl}", k if k >= 30 else None, t["n_" + rl], True)
    # pay by country
    cp = {}
    for r in rows:
        if r["s"]:
            if "Any data role" in r["g"]: cp.setdefault(r["country"], ([], []))[0].append(r["comp"])
            elif "Other developers" in r["g"]: cp.setdefault(r["country"], ([], []))[1].append(r["comp"])
    pc = {t["country"]: t for t in read_csv("pay_country.csv")}
    want = [c for c, (a, b) in cp.items() if len(a) >= 30 and len(b) >= 30]; agree("pay_country rows", len(pc), len(want), True)
    for c in want:
        a, b = cp[c]; t = pc[c]; lo, hi = interval(a); lab = "paycountry " + c
        agree(lab + " n", len(a), t["n_data"], True); agree(lab + " med", median(a), t["median_data"]); agree(lab + " lo", lo, t["ci_lo"]); agree(lab + " hi", hi, t["ci_hi"])
        agree(lab + " no", len(b), t["n_other"], True); agree(lab + " mo", median(b), t["median_other"]); agree(lab + " ratio", median(a) / median(b), t["ratio"])
    # selection and age
    sel = {t["key"]: t["value"] for t in read_csv("selection.csv")}
    S = lambda k, v: agree("selection " + k, v, sel[k], k in ("respondents", "with_country", "age_answered"))
    S("respondents", len(rows)); S("with_country", Nall)
    S("data_share_with_country", Nd / Nall)
    for c in sorted(allc, key=lambda c: -allc[c])[:5]: S("country_share_" + c, allc[c] / Nall)
    ages = [r["age"] for r in rows if r["age"] != ""]; S("age_answered", len(ages))
    S("age_18_34_share", sum(1 for a in ages if a in ("18-24 years old", "25-34 years old")) / len(ages)); S("age_55plus_share", sum(1 for a in ages if a in ("55-64 years old", "65 years or older")) / len(ages))
    so = [r["so"] for r in rows if r["so"] != ""]; S("so_account_yes_share", sum(1 for a in so if a == "Yes") / len(so)); S("pro_dev_share", sum(1 for r in rows if r["main"] == PRO) / len(rows))
    hd = [r for r in rows if r["dev"] != ""]
    def sh(pred):
        z = [r for r in hd if pred(r)]; return sum(1 for r in z if "Any data role" in r["g"]) / len(z)
    S("data_share_all", sh(lambda r: True)); S("data_share_excl_us", sh(lambda r: r["country"] != US)); S("data_share_excl_us_india", sh(lambda r: r["country"] not in (US, "India")))
    S("data_share_pro_devs", sh(lambda r: r["main"] == PRO)); S("data_share_us", sh(lambda r: r["country"] == US)); S("data_share_india", sh(lambda r: r["country"] == "India"))
    ad = sum(1 for r in rows if "Any data role" in r["g"] and r["age"] != "")
    for t in read_csv("age.csv"):
        a = t["age"]; na = sum(1 for r in rows if r["age"] == a); nd = sum(1 for r in rows if r["age"] == a and "Any data role" in r["g"])
        agree("age n_all " + a, na, t["n_all"], True); agree("age share_all " + a, na / len(ages), t["share_all"])
        agree("age n_data " + a, nd if nd >= 30 else None, t["n_data"], True); agree("age share_data " + a, nd / ad if nd >= 30 else None, t["share_data"])
    if BAD:
        print("\n".join(BAD[:30])); print(f"check.py: {len(BAD)} DISAGREEMENTS out of {N[0]}"); sys.exit(1)
    print(f"check.py: {N[0]} recomputed numbers agree with results/")


if __name__ == "__main__":
    main()
