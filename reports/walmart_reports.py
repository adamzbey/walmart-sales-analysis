"""The 10 required Walmart reports, built in Python from the gold tables.

    python walmart_reports.py            # reads Snowflake (uses the same env vars as the scripts)
    python walmart_reports.py --local    # reads the DuckDB test database instead

Writes one PNG per report to reports/output/ plus walmart_report.html with all of them.
Only current fact versions are used (is_current), so SCD2 history never double counts.
"""
import base64
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mt  # noqa: E402
import pandas as pd  # noqa: E402

OUT = Path(__file__).resolve().parent / "output"
OUT.mkdir(exist_ok=True)

BASE_SQL = """
select f.store_id, f.dept_id, f.date_id, d.store_date, d.isholiday, s.store_type, f.store_size,
       f.store_weekly_sales, f.fuel_price, f.store_temperature, f.cpi, f.unemployment,
       f.markdown1, f.markdown2, f.markdown3, f.markdown4, f.markdown5
from gold.walmart_fact_table f
join gold.walmart_date_dim  d on d.date_id = f.date_id
join gold.walmart_store_dim s on s.store_id = f.store_id and s.dept_id = f.dept_id
where f.is_current
"""

# Colours: one hue per store type, used on every chart that splits by type
TYPE_COLORS = {"A": "#2563EB", "B": "#0F766E", "C": "#D97706"}
BLUE, GREY, ORANGE = "#2563EB", "#94A3B8", "#D97706"


def load() -> pd.DataFrame:
    if "--local" in sys.argv:
        import duckdb

        db = os.environ.get("LOCAL_DB", str(Path(__file__).resolve().parents[1] / "data/local.duckdb"))
        con = duckdb.connect(db, read_only=True)
        df = con.execute(BASE_SQL).df()
        con.close()
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from sf import connect

        con = connect()
        df = con.cursor().execute(BASE_SQL).fetch_pandas_all()
        con.close()
    df.columns = [c.lower() for c in df.columns]
    df["store_date"] = pd.to_datetime(df["store_date"])
    num = [c for c in df.columns if c not in ("store_date", "isholiday", "store_type")]
    df[num] = df[num].apply(pd.to_numeric)
    df["year"] = df.store_date.dt.year
    df["month"] = df.store_date.dt.month
    return df


def money(x, _=None):
    if abs(x) >= 1e9:
        return f"${x / 1e9:.1f}B"
    if abs(x) >= 1e7:
        return f"${x / 1e6:.0f}M"
    if abs(x) >= 1e6:
        return f"${x / 1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"${x / 1e3:.0f}K"
    return f"${x:.0f}"


def style(ax, title, subtitle=None):
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=22 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color="#475569")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    path = OUT / f"{name}.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def store_week(df):
    """Store-week grain for columns that repeat on every department row."""
    return df.drop_duplicates(["store_id", "date_id"])


def r01_store_holiday(df):
    wk = df.groupby(["store_id", "store_date", "isholiday"], as_index=False).store_weekly_sales.sum()
    avg = wk.groupby(["store_id", "isholiday"]).store_weekly_sales.mean().unstack()
    fig, ax = plt.subplots(figsize=(13, 5))
    x = avg.index.values
    ax.bar(x - 0.2, avg["FALSE"], 0.4, color=GREY, label="Regular week")
    ax.bar(x + 0.2, avg["TRUE"], 0.4, color=BLUE, label="Holiday week")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xticks(x)
    ax.set_xlabel("Store")
    lift = (avg["TRUE"].sum() / avg["FALSE"].sum() - 1) * 100
    style(ax, "1. Weekly sales by store and holiday",
          f"Average sales per week. Holiday weeks run {lift:.1f}% above regular weeks across all 45 stores.")
    ax.legend(frameon=False)
    return save(fig, "01_sales_by_store_and_holiday")


def r02_temperature_year(df):
    wk = df.groupby(["store_id", "store_date", "year"], as_index=False).agg(
        sales=("store_weekly_sales", "sum"), temp=("store_temperature", "first"))
    wk["band"] = (wk.temp // 10 * 10).clip(0, 100).astype(int)
    g = wk.groupby(["year", "band"]).sales.mean().unstack(0)
    fig, ax = plt.subplots(figsize=(11, 5))
    for yr, col in zip(g.columns, ["#93C5FD", "#2563EB", "#1E3A8A"]):
        ax.plot(g.index, g[yr], marker="o", color=col, label=str(yr))
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xlabel("Store temperature that week (°F, 10-degree bands)")
    ax.set_xticks(g.index)
    style(ax, "2. Weekly sales by temperature and year",
          "Average store sales per week in each temperature band. Sales sag in the hottest weeks.")
    ax.legend(frameon=False, title="Year")
    return save(fig, "02_sales_by_temperature_and_year")


def r03_store_size(df):
    st = df.groupby(["store_id", "store_type", "store_size"], as_index=False).store_weekly_sales.sum()
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for t, grp in st.groupby("store_type"):
        ax.scatter(grp.store_size / 1000, grp.store_weekly_sales, s=60, color=TYPE_COLORS[t],
                   label=f"Type {t}", alpha=0.85, edgecolor="white")
    for _, r in st.nlargest(5, "store_weekly_sales").iterrows():
        ax.annotate(f"Store {int(r.store_id)}", (r.store_size / 1000, r.store_weekly_sales),
                    xytext=(5, 4), textcoords="offset points", fontsize=8.5)
    corr = st.store_size.corr(st.store_weekly_sales)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xlabel("Store size (thousand sq ft)")
    style(ax, "3. Weekly sales by store size",
          f"Total sales Feb 2010 to Oct 2012, one dot per store. Correlation with size: {corr:.2f}.")
    ax.legend(frameon=False)
    return save(fig, "03_sales_by_store_size")


def r04_type_month(df):
    g = df.groupby(["month", "store_type"]).store_weekly_sales.sum().unstack()
    fig, ax = plt.subplots(figsize=(11, 5))
    for t in g.columns:
        ax.plot(g.index, g[t], marker="o", color=TYPE_COLORS[t], label=f"Type {t}")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
                                 "Nov", "Dec"])
    style(ax, "4. Weekly sales by store type and month",
          "Total sales by calendar month, all years combined. Jan, Nov and Dec have only 2 years of data.")
    ax.legend(frameon=False)
    return save(fig, "04_sales_by_store_type_and_month")


def r05_markdown(df):
    sw = store_week(df)
    md = ["markdown1", "markdown2", "markdown3", "markdown4", "markdown5"]
    g = sw.groupby("year")[md].sum()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1, 1.6]})
    x = range(len(g.index))
    colors = ["#1E3A8A", "#2563EB", "#60A5FA", "#0F766E", "#D97706"]
    for i, (c, col) in enumerate(zip(md, colors)):
        ax.bar([v + (i - 2) * 0.15 for v in x], g[c], 0.15, color=col, label=c.replace("markdown", "MarkDown"))
    ax.set_xticks(list(x), g.index.astype(str))
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    style(ax, "5. Markdowns by year and store", "Markdown data starts Nov 2011.")
    ax.legend(frameon=False, fontsize=8)
    top = sw[sw.year == 2012].groupby("store_id")[md].sum().sum(axis=1).nlargest(15).sort_values()
    ax2.barh([f"Store {s}" for s in top.index], top.values, color=BLUE)
    ax2.xaxis.set_major_formatter(mt.FuncFormatter(money))
    style(ax2, "Top 15 stores by total 2012 markdowns")
    ax2.grid(axis="x", color="#E2E8F0")
    ax2.grid(axis="y", visible=False)
    return save(fig, "05_markdowns_by_year_and_store")


def r06_store_type(df):
    by_type = df.groupby("store_type").store_weekly_sales.sum()
    st = df.groupby(["store_id", "store_type"], as_index=False).store_weekly_sales.sum()
    st = st.sort_values(["store_type", "store_weekly_sales"], ascending=[False, True])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 8), gridspec_kw={"width_ratios": [1, 1.7]})
    share = by_type / by_type.sum() * 100
    ax.bar(by_type.index, by_type.values, color=[TYPE_COLORS[t] for t in by_type.index])
    for t, v in by_type.items():
        ax.text(t, v, f"{money(v)}\n{share[t]:.0f}%", ha="center", va="bottom", fontsize=10)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xlabel("Store type")
    style(ax, "6. Weekly sales by store type", "Total sales and share of all sales.")
    ax2.barh([f"{int(s)}" for s in st.store_id], st.store_weekly_sales,
             color=[TYPE_COLORS[t] for t in st.store_type])
    ax2.xaxis.set_major_formatter(mt.FuncFormatter(money))
    ax2.tick_params(axis="y", labelsize=7)
    ax2.set_ylabel("Store")
    style(ax2, "Every store, coloured by type")
    ax2.grid(axis="x", color="#E2E8F0")
    ax2.grid(axis="y", visible=False)
    return save(fig, "06_sales_by_store_type")


def r07_fuel(df):
    sw = store_week(df)
    weekly = sw.groupby("store_date").fuel_price.mean()
    yearly = sw.groupby("year").fuel_price.mean()
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(weekly.index, weekly.values, color=BLUE, linewidth=1.6)
    for yr, v in yearly.items():
        ax.hlines(v, pd.Timestamp(f"{yr}-01-01"), pd.Timestamp(f"{yr}-12-31"), color=ORANGE,
                  linestyles="--", linewidth=1.2)
        ax.text(pd.Timestamp(f"{yr}-06-15"), v - 0.07 if yr == 2010 else v + 0.03, f"{yr} avg ${v:.2f}", color=ORANGE,
                ha="center", fontsize=9)
    ax.set_xlim(weekly.index.min(), weekly.index.max())
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"${v:.2f}"))
    style(ax, "7. Fuel price by year",
          "Average price per gallon across the 45 store regions, weekly, with each year's average.")
    return save(fig, "07_fuel_price_by_year")


def r08_year_month_day(df):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), gridspec_kw={"width_ratios": [0.6, 1.2, 1.6]})
    yr = df.groupby("year").store_weekly_sales.sum()
    axes[0].bar(yr.index.astype(str), yr.values, color=BLUE)
    style(axes[0], "8. Sales by year", "2010 starts Feb 5; 2012 ends Oct 26.")
    mo = df.groupby("month").store_weekly_sales.sum()
    axes[1].bar(mo.index, mo.values, color=BLUE)
    axes[1].set_xticks(range(1, 13), list("JFMAMJJASOND"))
    style(axes[1], "By month", "All years combined.")
    day = df.groupby(df.store_date.dt.day).store_weekly_sales.sum()
    axes[2].bar(day.index, day.values, color=BLUE)
    axes[2].set_xlabel("Day of month the sales week ends")
    style(axes[2], "By day of month", "Each week is dated by its Friday.")
    for a in axes:
        a.yaxis.set_major_formatter(mt.FuncFormatter(money))
    return save(fig, "08_sales_by_year_month_day")


def r09_cpi(df):
    wk = df.groupby(["store_id", "store_date", "store_type"], as_index=False).agg(
        sales=("store_weekly_sales", "sum"), cpi=("cpi", "first"))
    fig, ax = plt.subplots(figsize=(11, 5))
    for t, grp in wk.groupby("store_type"):
        ax.scatter(grp.cpi, grp.sales, s=6, alpha=0.35, color=TYPE_COLORS[t], label=f"Type {t}")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_xlabel("Consumer Price Index (CPI) in the store's region")
    style(ax, "9. Weekly sales by CPI",
          "One dot per store per week. CPI splits stores into two regional groups (~130 and ~210); "
          "sales levels overlap in both.")
    ax.legend(frameon=False, markerscale=4)
    return save(fig, "09_sales_by_cpi")


def r10_department(df):
    dep = df.groupby("dept_id").store_weekly_sales.sum().sort_values(ascending=False)
    top = dep.head(10).sort_values()
    total = dep.sum()
    fig, ax = plt.subplots(figsize=(11, 5))
    colors = [BLUE if i >= len(top) - 5 else GREY for i in range(len(top))]
    ax.barh([f"Dept {d}" for d in top.index], top.values, color=colors)
    for i, v in enumerate(top.values):
        ax.text(v, i, f"  {money(v)}  ({v / total * 100:.1f}%)", va="center", fontsize=9)
    ax.xaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.grid(axis="x", color="#E2E8F0")
    ax.grid(axis="y", visible=False)
    top5 = dep.head(5).sum() / total * 100
    style(ax, "10. Department-wise weekly sales",
          f"Top 10 of {len(dep)} departments. The top 5 (blue) make {top5:.0f}% of the "
          f"{money(total)} total.")
    return save(fig, "10_department_sales")


def main():
    df = load()
    total = df.store_weekly_sales.sum()
    print(f"   {len(df):,} current fact rows, total sales ${total:,.2f}")
    reports = [r01_store_holiday, r02_temperature_year, r03_store_size, r04_type_month, r05_markdown,
               r06_store_type, r07_fuel, r08_year_month_day, r09_cpi, r10_department]
    paths = []
    for r in reports:
        p = r(df)
        paths.append(p)
        print(f"   wrote {p.relative_to(OUT.parent)}")
    imgs = "\n".join(
        f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" alt="{p.stem}">'
        for p in paths)
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Walmart sales analysis</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1200px;margin:32px auto;padding:0 16px;color:#0F172A}}
img{{width:100%;margin:12px 0 28px;border:1px solid #E2E8F0;border-radius:8px}}</style></head><body>
<h1>Walmart sales analysis</h1>
<p>{len(df):,} store-department-weeks, Feb 2010 to Oct 2012. Total sales ${total:,.2f}.
Built from Snowflake gold tables (dbt), current fact versions only.</p>
{imgs}</body></html>"""
    (OUT / "walmart_report.html").write_text(html)
    print(f"   wrote output/walmart_report.html")


if __name__ == "__main__":
    main()
