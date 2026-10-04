"""Step 6: charts.   ./venv/bin/python charts.py -> charts/00_cover.png, 01_roles.png, 02_tools.png, 03_bundles.png, 04_pay.png, 05_geo.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY, GREEN = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96", "#3aa876"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
RO = pd.read_csv(R / "roles.csv"); PA = pd.read_csv(R / "pay_role.csv"); TO = pd.read_csv(R / "tools_role.csv"); BU = pd.read_csv(R / "bundles.csv").set_index("group"); PR = pd.read_csv(R / "pairs.csv")
AU = pd.read_csv(R / "audit.csv").set_index(["edition", "key"])["value"]
GE = pd.read_csv(R / "geo.csv"); SE = pd.read_csv(R / "selection.csv").set_index("key")["value"]
ROLES = ["Data engineer", "AI/ML engineer", "Data scientist", "Data or business analyst"]
SHORT = {"Data engineer": "Data engineer", "AI/ML engineer": "AI/ML engineer", "Data scientist": "Data scientist", "Data or business analyst": "Analyst", "Other developers": "Other developers", "Any data role": "Any data role"}
CTRY = {"United States of America": "United States", "United Kingdom of Great Britain and Northern Ireland": "United Kingdom"}
GROUPS = ROLES + ["Other developers"]
COL = {"Data engineer": BLUE, "AI/ML engineer": ORANGE, "Data scientist": GREEN, "Data or business analyst": "#c9b458", "Other developers": GRAY}
r25 = RO[RO.edition == 2025].set_index("group"); p25 = PA[PA.edition == 2025].set_index("group"); t25 = TO[TO.edition == 2025]


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def roles(axes):
    ax = axes[0]; y = np.arange(4)[::-1]; v = [r25.loc[g, "n"] for g in ROLES]; ax.barh(y, v, color=[COL[g] for g in ROLES], height=0.6)
    for yi, g, n in zip(y, ROLES, v): ax.text(n + 12, yi, f"{n:,}  ({100 * r25.loc[g, 'share_of_respondents']:.1f}%)", va="center", fontsize=9.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([SHORT[g] for g in ROLES]); ax.set_xlim(0, 1050); ax.grid(axis="y", visible=False); ax.set_xlabel(f"respondents (share of the {int(AU[(2025, 'devtype_answered')]):,} who named a job)", fontsize=9.5); ax.set_title("Who picks a data job title", fontsize=12)
    ax = axes[1]; x = np.arange(4); w = 0.38
    ax.bar(x - w / 2, [100 * r25.loc[g, "share_pro_dev"] for g in ROLES], w, color=BLUE, label="say they are developers by profession")
    ax.bar(x + w / 2, [100 * r25.loc[g, "share_employed"] for g in ROLES], w, color=GRAY, label="employed")
    for xi, g in zip(x, ROLES):
        ax.text(xi - w / 2, 100 * r25.loc[g, "share_pro_dev"] + 1.5, f"{100 * r25.loc[g, 'share_pro_dev']:.0f}", ha="center", fontsize=9, color=INK); ax.text(xi + w / 2, 100 * r25.loc[g, "share_employed"] + 1.5, f"{100 * r25.loc[g, 'share_employed']:.0f}", ha="center", fontsize=9, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([SHORT[g] for g in ROLES], fontsize=9); ax.set_ylim(0, 128); ax.set_yticks([0, 20, 40, 60, 80, 100]); ax.set_ylabel("% of the role"); ax.grid(axis="x", visible=False); ax.legend(frameon=False, labelcolor=INK, fontsize=8.5, loc="upper right"); ax.set_title("A developers' survey: analysts mostly are not", fontsize=12)


def tools(ax):
    names = [t for k in ("language", "database", "platform") for t in t25[t25.kind == k].tool.unique()]
    M = np.array([[100 * t25[(t25.tool == t) & (t25.group == g)].share.iloc[0] for t in names] for g in GROUPS])
    cm = LinearSegmentedColormap.from_list("b", ["#141a22", BLUE]); ax.imshow(M, cmap=cm, vmin=0, vmax=100, aspect="auto"); ax.grid(False)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]): ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=8, color=INK if M[i, j] > 35 else DIM)
    lab = {"Bash/Shell (all shells)": "Bash", "Microsoft SQL Server": "SQL Server", "Databricks SQL": "Databricks", "Amazon Web Services (AWS)": "AWS", "Microsoft Azure": "Azure", "Google Cloud": "GCP", "JavaScript": "JS"}
    ax.set_xticks(range(len(names))); ax.set_xticklabels([lab.get(n, n) for n in names], rotation=45, ha="right", fontsize=8.5); ax.set_yticks(range(len(GROUPS))); ax.set_yticklabels([SHORT[g] for g in GROUPS], fontsize=9.5)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0); ax.set_title("% of each group who worked with the tool in the past year (language | database | platform)", fontsize=11)
    for x in (7.5, 14.5): ax.axvline(x, color=BG, linewidth=3)


def bundles(axes):
    ax = axes[0]; y = np.arange(len(GROUPS))[::-1]; left = np.zeros(len(GROUPS))
    for k, lab, c in (("python_and_sql", "Python and SQL", BLUE), ("python_no_sql", "Python, no SQL", GREEN), ("sql_no_python", "SQL, no Python", ORANGE), ("neither", "neither", "#3a3a3a")):
        v = np.array([100 * BU.loc[g, k] for g in GROUPS]); ax.barh(y, v, left=left, color=c, height=0.62, label=lab)
        for yi, vi, li in zip(y, v, left):
            if vi >= 7: ax.text(li + vi / 2, yi, f"{vi:.0f}", ha="center", va="center", fontsize=8.5, color=INK)
        left += v
    ax.set_yticks(y); ax.set_yticklabels([SHORT[g] for g in GROUPS], fontsize=9.5); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False); ax.set_xlabel("% of the group", fontsize=9.5); ax.legend(frameon=False, labelcolor=INK, fontsize=8, ncol=4, loc="lower center", bbox_to_anchor=(0.45, 1.0), columnspacing=0.8, handlelength=1); ax.set_title("The language bundle", fontsize=12, pad=26)
    ax = axes[1]; top = PR.head(8).iloc[::-1]; lab = {"Bash/Shell (all shells)": "Bash", "Microsoft SQL Server": "SQL Server", "Databricks SQL": "Databricks", "Amazon Web Services (AWS)": "AWS", "Microsoft Azure": "Azure", "Google Cloud": "GCP"}
    ax.barh(range(8), top.lift, color=BLUE, height=0.6)
    for i, (a, b, l, n) in enumerate(zip(top.tool_a, top.tool_b, top.lift, top.n_both)): ax.text(l + 0.04, i, f"{l:.1f}x  (n={n})", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(8)); ax.set_yticklabels([f"{lab.get(a, a)} + {lab.get(b, b)}" for a, b in zip(top.tool_a, top.tool_b)], fontsize=9); ax.axvline(1, color=DIM, linestyle=":", linewidth=1); ax.set_xlim(0, 3.7); ax.grid(axis="y", visible=False)
    ax.set_xlabel("lift: how much likelier than chance the two travel together", fontsize=9.5); ax.set_title("Tools that cluster (data roles)", fontsize=12, pad=26)


def pay(axes, fs=9):
    ax = axes[0]; x = np.arange(5); v = [p25.loc[g, "median"] / 1000 for g in GROUPS]
    ax.bar(x, v, color=[COL[g] for g in GROUPS], width=0.6); ax.errorbar(x, v, yerr=[[(p25.loc[g, "median"] - p25.loc[g, "ci_lo"]) / 1000 for g in GROUPS], [(p25.loc[g, "ci_hi"] - p25.loc[g, "median"]) / 1000 for g in GROUPS]], fmt="none", ecolor=INK, capsize=4, linewidth=1.2)
    for xi, vi in zip(x, v): ax.text(xi, 3, f"${vi:.0f}k", ha="center", fontsize=fs, color=BG, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([SHORT[g].replace(" ", "\n", 1) if len(SHORT[g]) > 12 else SHORT[g] for g in GROUPS], fontsize=8.5); ax.set_ylim(0, 125); ax.set_ylabel("median pay, USD thousand"); ax.grid(axis="x", visible=False); ax.set_title("Raw median pay (all countries mixed)", fontsize=12)
    ax = axes[1]; v = [p25.loc[g, "ratio_median"] for g in GROUPS]
    ax.bar(x, v, color=[COL[g] for g in GROUPS], width=0.6); ax.errorbar(x, v, yerr=[[p25.loc[g, "ratio_median"] - p25.loc[g, "ratio_lo"] for g in GROUPS], [p25.loc[g, "ratio_hi"] - p25.loc[g, "ratio_median"] for g in GROUPS]], fmt="none", ecolor=INK, capsize=4, linewidth=1.2)
    for xi, vi in zip(x, v): ax.text(xi, 0.04, f"{vi:.2f}", ha="center", fontsize=fs, color=BG, fontweight="bold")
    ax.axhline(1, color=DIM, linestyle=":", linewidth=1); ax.set_xticks(x); ax.set_xticklabels([SHORT[g].replace(" ", "\n", 1) if len(SHORT[g]) > 12 else SHORT[g] for g in GROUPS], fontsize=8.5); ax.set_ylim(0, 1.6); ax.grid(axis="x", visible=False)
    ax.set_ylabel("pay vs peers (1.00 = same)"); ax.set_title("Same country and experience", fontsize=12)


def geo(axes):
    g = GE.head(10).iloc[::-1]; y = np.arange(10); ax = axes[0]; nm = [CTRY.get(c, c) for c in g.country]
    ax.barh(y + 0.19, 100 * g.share_of_all, 0.38, color=GRAY, label="all respondents"); ax.barh(y - 0.19, 100 * g.share_of_data, 0.38, color=BLUE, label="data-role respondents")
    for yi, a, b in zip(y, g.share_of_all, g.share_of_data): ax.text(100 * b + 0.4, yi - 0.19, f"{100 * b:.1f}", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(nm, fontsize=9); ax.grid(axis="y", visible=False); ax.set_xlim(0, 27); ax.set_xlabel("% of respondents who named a country", fontsize=9.5); ax.legend(frameon=False, labelcolor=INK, fontsize=8.5, loc="lower right"); ax.set_title("Where the answers come from", fontsize=12)
    ax = axes[1]; ax.barh(y, 100 * g.data_share_in_country, color=BLUE, height=0.6); ov = 100 * SE["data_share_with_country"]; ax.axvline(ov, color=ORANGE, linestyle="--", linewidth=1.3)
    ax.text(ov + 0.12, 10.05, f"all with a country: {ov:.1f}%", color=ORANGE, fontsize=8.5, va="center"); ax.set_ylim(-0.6, 10.5)
    for yi, v, n in zip(y, g.data_share_in_country, g.n_data): ax.text(max(100 * v, ov) + 0.12, yi, f"{100 * v:.1f}%  (n={n})", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([]); ax.set_xlim(0, 10); ax.grid(axis="y", visible=False); ax.set_xlabel("data-role respondents as % of the country's respondents", fontsize=9.5); ax.set_title("A flat share everywhere", fontsize=12)


def cover():
    fig, axes = plt.subplots(1, 2, figsize=(14, 8))
    ax = axes[0]; x = np.arange(5); v = [p25.loc[g, "ratio_median"] for g in GROUPS]
    ax.bar(x, v, color=[COL[g] for g in GROUPS], width=0.62); ax.errorbar(x, v, yerr=[[p25.loc[g, "ratio_median"] - p25.loc[g, "ratio_lo"] for g in GROUPS], [p25.loc[g, "ratio_hi"] - p25.loc[g, "ratio_median"] for g in GROUPS]], fmt="none", ecolor=INK, capsize=5, linewidth=1.5)
    for xi, vi in zip(x, v): ax.text(xi, 0.04, f"{vi:.2f}", ha="center", fontsize=13, color=BG, fontweight="bold")
    ax.axhline(1, color=DIM, linestyle=":", linewidth=1); ax.set_xticks(x); ax.set_xticklabels([SHORT[g].replace(" ", "\n", 1) if len(SHORT[g]) > 12 else SHORT[g] for g in GROUPS], fontsize=11); ax.set_ylim(0, 1.6); ax.grid(axis="x", visible=False)
    ax.set_ylabel("pay vs peers in the same country and experience (1.00 = same)", fontsize=11); ax.set_title("Pay, like for like", fontsize=15)
    ax = axes[1]; y = np.arange(5)[::-1]; v = [100 * BU.loc[g, "python_and_sql"] for g in GROUPS]; ax.barh(y, v, color=[COL[g] for g in GROUPS], height=0.6)
    for yi, vi in zip(y, v): ax.text(vi + 1, yi, f"{vi:.0f}%", va="center", fontsize=13, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([SHORT[g] for g in GROUPS], fontsize=11); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False); ax.set_xlabel("% who worked with both Python and SQL in the past year", fontsize=11); ax.set_title("The toolbox", fontsize=15)
    fig.suptitle(f"Data roles share a Python + SQL toolbox ({100 * BU.loc['Any data role', 'python_and_sql']:.0f}% vs {100 * BU.loc['Other developers', 'python_and_sql']:.0f}% of other developers) and earn {100 * (p25.loc['Any data role', 'ratio_median'] - 1):.0f}% more than peers in the same country and experience; AI/ML engineers ({p25.loc['AI/ML engineer', 'ratio_median']:.2f}x) and analysts ({p25.loc['Data or business analyst', 'ratio_median']:.2f}x) are the extremes", x=0.01, ha="left", fontsize=17, color=INK, y=0.985, wrap=True)
    fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(HERE / "charts" / "00_cover.png", dpi=100); plt.close(fig)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    cover()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9)); roles(ax); save(fig, "01_roles.png")
    fig, ax = plt.subplots(figsize=(10, 3.9)); tools(ax); save(fig, "02_tools.png")
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2)); bundles(ax); save(fig, "03_bundles.png")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9)); pay(ax); save(fig, "04_pay.png")
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2)); geo(ax); save(fig, "05_geo.png")


if __name__ == "__main__":
    main()
