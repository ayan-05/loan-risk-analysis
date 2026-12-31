"""Interactive dashboard. Run:  streamlit run dashboard/app.py
Uses only two small summary files, so it also runs on Streamlit Community Cloud without the raw data."""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, RAMP3 = "#257de0", "#f47230", ["#84b9f3", "#257de0", "#0e3d7e"]
st.set_page_config(page_title="Loan Default Risk", page_icon="📊", layout="wide")


@st.cache_data
def load():
    return pd.read_csv(ROOT / "data/processed/portfolio_summary.csv"), pd.read_csv(ROOT / "reports/risk_bands_test.csv")


df, bands = load()


def rates(d, by):
    """Add up counts first, then divide. Averaging ready-made rates would give small groups too much weight."""
    g = d.groupby(by, as_index=False)[["loans", "defaults", "amount_lent", "net_received", "interest", "principal_lost"]].sum()
    g["rate"] = g.defaults / g.loans * 100
    return g


def show(fig, y, key):
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), yaxis_title=y, xaxis_title=None, bargap=.35, bargroupgap=.06,
                      font=dict(family="Segoe UI, Arial"), legend=dict(orientation="h", y=1.12, x=0), hoverlabel=dict(font_size=13))
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def bar(g, x, key, y="rate", unit="%", colors=BLUE, label="Default rate (%)"):
    fig = go.Figure(go.Bar(x=g[x], y=g[y], marker_color=colors, customdata=g.loans, text=g[y].map(lambda v: f"{v:.1f}{unit}"),
                           textposition="outside", cliponaxis=False, hovertemplate="%{x}<br>%{y:.2f}" + unit + "<br>%{customdata:,} loans<extra></extra>"))
    fig.update_yaxes(range=[0, g[y].max() * 1.15])          # start at zero, leave room for labels
    show(fig, label, key)


st.sidebar.title("Loan Default Risk")
PAGES = ["Portfolio overview", "Risk and repayment"]
page = st.sidebar.radio("Page", PAGES, index=1 if st.query_params.get("page") == "2" else 0)     # ?page=2 links to page 2
st.sidebar.subheader("Filters")
years = st.sidebar.slider("Issue year", int(df.issue_year.min()), int(df.issue_year.max()), (int(df.issue_year.min()), int(df.issue_year.max())))
terms = st.sidebar.multiselect("Term (months)", [36, 60], [36, 60])
grades = st.sidebar.multiselect("Grade", sorted(df.grade.unique()), sorted(df.grade.unique()))
d = df[df.issue_year.between(*years) & df.term.isin(terms) & df.grade.isin(grades)]
st.sidebar.caption("LendingClub (US), loans issued 2007 to Feb 2016 whose full term ended before Mar 2019. US dollars. "
                   "Patterns are links, not proof of cause.")
if d.empty:
    st.warning("No loans match these filters. Choose at least one term and one grade.")
    st.stop()

st.title(page)
if page == "Portfolio overview":
    k = st.columns(5)
    k[0].metric("Total loans", f"{d.loans.sum():,}")
    k[1].metric("Amount lent", f"${d.amount_lent.sum()/1e9:.2f}B")
    k[2].metric("Default rate", f"{d.defaults.sum()/d.loans.sum():.2%}")
    k[3].metric("Average interest rate", f"{d.sum_int_rate.sum()/d.loans.sum():.2f}%")
    k[4].metric("Principal lost", f"${d.principal_lost.sum()/1e6:,.0f}M")
    a, b = st.columns(2)
    with a:
        st.subheader("Default rate by issue year")
        t, fig = rates(d, ["term", "issue_year"]), go.Figure()
        for term, c in ((36, BLUE), (60, ORANGE)):
            s = t[(t.term == term) & (t.loans >= 1000)]
            if len(s):
                fig.add_scatter(x=s.issue_year, y=s.rate, name=f"{term} months", mode="lines+markers", line=dict(color=c, width=2),
                                marker_size=8, customdata=s.loans, hovertemplate="%{x}: %{y:.2f}%<br>%{customdata:,} loans<extra>" + str(term) + "m</extra>")
        fig.update_yaxes(rangemode="tozero")
        show(fig, "Default rate (%)", "trend")
        st.caption("Terms are kept apart because 60-month loans exist only for 2010-2014 here. Points under 1,000 loans are hidden.")
    with b:
        st.subheader("Default rate by grade")
        bar(rates(d, "grade"), "grade", "grade")
        st.caption("A is LendingClub's safest grade, G the riskiest.")
    st.subheader("Money by grade")
    g = rates(d, "grade")
    g["lost"], g["back"] = g.principal_lost / g.amount_lent * 100, g.net_received / g.amount_lent * 100
    st.dataframe(pd.DataFrame({"Grade": g.grade, "Loans": g.loans, "Default rate %": g.rate, "Lent ($M)": g.amount_lent / 1e6,
                               "Received ($M)": g.net_received / 1e6, "Principal lost ($M)": g.principal_lost / 1e6,
                               "Lost per $100": g.lost, "Received per $100": g.back})
                 .style.format({"Loans": "{:,}", "Default rate %": "{:.2f}", "Lent ($M)": "{:,.1f}", "Received ($M)": "{:,.1f}",
                                "Principal lost ($M)": "{:,.1f}", "Lost per $100": "{:.2f}", "Received per $100": "{:.2f}"}),
                 hide_index=True, width="stretch")
    st.caption("Received per $100 is over the whole loan life, not per year. Pick one term before comparing grades: risky grades hold more 60-month loans.")
else:
    a, b = st.columns(2)
    with a:
        st.subheader("EMI as a share of monthly income")
        g = rates(d, "emi_band"); g["emi_band"] = g.emi_band.str[3:]
        bar(g, "emi_band", "emi")
    with b:
        st.subheader("Yearly income ($)")
        g = rates(d, "income_band"); g["income_band"] = g.income_band.str[3:]
        bar(g, "income_band", "inc")
    a, b = st.columns(2)
    with a:
        st.subheader("Loan purpose")
        g = rates(d, "purpose_group").sort_values("rate", ascending=False); g["purpose_group"] = g.purpose_group.str.replace("_", " ")
        bar(g, "purpose_group", "purpose")
        st.caption("Six largest purposes; the rest are grouped as 'all other'.")
    with b:
        st.subheader("Interest and fees versus principal lost")
        g, fig = rates(d, "grade"), go.Figure()
        g["income"] = (g.net_received - g.amount_lent + g.principal_lost) / g.amount_lent * 100
        g["lost"] = g.principal_lost / g.amount_lent * 100
        for col, name, c in (("income", "Interest and fees", BLUE), ("lost", "Principal lost", ORANGE)):
            fig.add_bar(x=g.grade, y=g[col], name=name, marker_color=c, hovertemplate="Grade %{x}<br>$%{y:.2f} per $100<extra>" + name + "</extra>")
        show(fig, "Dollars per 100 lent", "money")
        st.caption("Choose one term in the filters for a fair comparison.")
    st.subheader("Model risk bands on unseen loans")
    st.caption("Logistic regression trained on 2007-2013, tested on 2014 to Feb 2016. The filters do not change this section. Learning prototype, not a lending system.")
    a, b = st.columns([2, 3])
    r = bands.assign(rate=bands.actual_rate * 100, name=bands.risk_band.str[3:])
    with a:
        bar(r, "name", "bands", colors=RAMP3, label="Actual default rate (%)")
    with b:
        st.dataframe(pd.DataFrame({"Band": r.name, "Loans": r.loans, "Predicted %": r.predicted_rate * 100, "Actual %": r.rate,
                                   "Share of defaults %": r.share_of_defaults * 100, "Net gain per $100": r.net_gain_pct * 100})
                     .style.format({"Loans": "{:,}", "Predicted %": "{:.1f}", "Actual %": "{:.1f}", "Share of defaults %": "{:.1f}", "Net gain per $100": "{:.2f}"}),
                     hide_index=True, width="stretch")
