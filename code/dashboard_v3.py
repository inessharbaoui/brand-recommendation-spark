import html
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

CSV = r"C:\electronics_project\clean\brand_scores_final.csv"
CREAM, PEACH, PINK, ROSE = "#FFF7E8", "#FFD9A8", "#FFB3D1", "#F28BB3"
LAV, LAV_D, BLUE, BLUE_D = "#D9C3FF", "#B79CF0", "#8FB4FF", "#5B7BE5"
MINT, MINT_D, INK, SOFT = "#CDEFD9", "#6CC7A0", "#3B3F6B", "#6B6F9A"
SEQ = [ROSE, BLUE_D, MINT_D, "#F5B97A", LAV_D, PINK, BLUE, MINT]

st.set_page_config(page_title="Brand Recommender", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] {font-family: 'Inter', sans-serif;}
.stApp {background: linear-gradient(160deg, @CREAM@ 0%, #FFF0F6 45%, #F3EAFF 100%); color: @INK@;}
.stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {color: @INK@;}
header[data-testid="stHeader"] {background: transparent;}
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.2rem; max-width: 1250px;}
section[data-testid="stSidebar"] {background: linear-gradient(180deg, #F3EAFF, #FFEAF3); border-right: 1px solid rgba(183,156,240,0.35);}
.hero {border-radius: 26px; padding: 34px 38px; margin-bottom: 22px;
  background: linear-gradient(120deg, @PINK@ 0%, @LAV@ 55%, @BLUE@ 100%);
  box-shadow: 0 14px 40px rgba(183,156,240,0.35);}
.hero h1 {font-family: 'DM Serif Display', serif; font-size: 2.8rem; margin: 0; color: @INK@;}
.hero p {margin: 6px 0 0 0; color: @INK@; font-size: 1.02rem;}
.kpi {background: rgba(255,255,255,0.75); border: 1px solid rgba(183,156,240,0.45); border-radius: 18px;
  padding: 16px 18px; box-shadow: 0 6px 18px rgba(183,156,240,0.18);}
.kpi .l {font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase; color: @SOFT@;}
.kpi .v {font-family: 'DM Serif Display', serif; font-size: 2rem; color: @INK@; line-height: 1.2;}
.kpi .s {font-size: 0.78rem; color: @SOFT@;}
.podium {display: flex; gap: 16px; align-items: flex-end; margin: 14px 0 6px 0;}
.pod {flex: 1; border-radius: 22px; padding: 18px 16px; text-align: center;
  background: rgba(217,195,255,0.40); border: 1px solid rgba(183,156,240,0.5);}
.pod.first {padding: 30px 16px; background: linear-gradient(160deg, @PINK@, @LAV@);
  border: 1px solid rgba(242,139,179,0.6); box-shadow: 0 14px 34px rgba(242,139,179,0.35);}
.pod .rk {font-size: 0.72rem; letter-spacing: 0.16em; text-transform: uppercase; color: @SOFT@;}
.pod .nm {font-family: 'DM Serif Display', serif; font-size: 1.7rem; color: @INK@; margin: 4px 0;}
.pod .sc {font-size: 1.05rem; color: @INK@;}
.badge {display: inline-block; margin-top: 8px; padding: 3px 10px; border-radius: 999px; font-size: 0.7rem;
  background: rgba(255,255,255,0.8); color: @INK@;}
.insight {border-left: 4px solid @ROSE@; background: rgba(255,179,209,0.25); border-radius: 0 14px 14px 0;
  padding: 12px 16px; margin: 14px 0; color: @INK@;}
.chips {display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 18px 0;}
.chip {padding: 6px 14px; border-radius: 999px; background: rgba(143,180,255,0.28);
  border: 1px solid rgba(91,123,229,0.4); color: @INK@; font-size: 0.82rem;}
.stTabs [data-baseweb="tab"] {font-weight: 600; color: @INK@;}
.stTabs [aria-selected="true"] {color: @ROSE@;}
</style>
"""
for k, v in {"@CREAM@": CREAM, "@PINK@": PINK, "@LAV@": LAV, "@BLUE@": BLUE, "@INK@": INK,
             "@SOFT@": SOFT, "@ROSE@": ROSE}.items():
    CSS = CSS.replace(k, v)
st.markdown(CSS, unsafe_allow_html=True)


def rgba(h, a):
    h = h.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def style(fig, h=None):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=INK, family="Inter"), margin=dict(l=0, r=0, t=30, b=0),
                      legend=dict(bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(gridcolor="rgba(59,63,107,0.10)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(59,63,107,0.10)", zeroline=False)
    if h:
        fig.update_layout(height=h)
    return fig


def kpi(label, value, sub=""):
    return (f'<div class="kpi"><div class="l">{html.escape(label)}</div>'
            f'<div class="v">{html.escape(str(value))}</div><div class="s">{html.escape(sub)}</div></div>')


@st.cache_data
def load():
    d = pd.read_csv(CSV, encoding="utf-8-sig")
    need = {"product_type", "aspect", "brand_clean", "n", "score", "lo", "hi", "precision", "low_confidence"}
    missing = need - set(d.columns)
    if missing:
        st.error("Missing columns in the CSV: " + ", ".join(sorted(missing)))
        st.write("Columns found:", list(d.columns))
        st.stop()
    d["low_confidence"] = d["low_confidence"].astype(str).str.lower().eq("true")
    return d


d = load()

st.markdown("""<div class="hero"><h1>Brand Recommender</h1>
<p>Spark pipeline on 13.8M Amazon Electronics reviews. Rankings come from sentence-level sentiment about the aspects that matter to you.</p></div>""",
            unsafe_allow_html=True)

# ---------- sidebar ----------
st.sidebar.markdown("### Your priorities")
pt = st.sidebar.selectbox("Product type", sorted(d.product_type.unique()))
base = d[d.product_type == pt]
hide_low = st.sidebar.checkbox("Hide low-confidence aspects", value=False)
sub = base[~base.low_confidence] if hide_low else base
aspects = sorted(sub.aspect.unique())
if not aspects:
    st.warning("No aspect left with these settings.")
    st.stop()
chosen = st.sidebar.multiselect("Aspects that matter to you", aspects, default=aspects[:3])
if not chosen:
    st.info("Choose at least one aspect in the sidebar.")
    st.stop()
weights = {a: st.sidebar.slider("Weight: " + a, 0, 10, 5) for a in chosen}
min_n = st.sidebar.slider("Minimum sentences per brand and aspect", 0, 5000, 500, 100)
top = st.sidebar.slider("Brands shown", 3, 20, 10)

# ---------- computation ----------
s = sub[sub.aspect.isin(chosen) & (sub.n >= min_n)]


def pv(col):
    return s.pivot_table(index="brand_clean", columns="aspect", values=col, aggfunc="first").reindex(columns=chosen)


sc, lo, hi, nn = pv("score"), pv("lo"), pv("hi"), pv("n")
sc = sc.dropna()
if sc.empty:
    st.warning("No brand has all the chosen aspects with this minimum. Lower the minimum or choose fewer aspects.")
    st.stop()
lo, hi, nn = lo.loc[sc.index], hi.loc[sc.index], nn.loc[sc.index]
w = pd.Series(weights).reindex(chosen).astype(float)
if w.sum() == 0:
    st.warning("Set at least one weight above 0.")
    st.stop()
w = w / w.sum()
r = pd.DataFrame({"score": sc.dot(w), "lo": lo.dot(w), "hi": hi.dot(w), "min_n": nn.min(axis=1)})
r = r.sort_values("score", ascending=False)
r["tie_with_top"] = r["hi"] >= r["lo"].iloc[0]
view = r.head(top)
leader = str(view.index[0])
best_aspect = sc.loc[view.index[0], chosen].idxmax()

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("Top brand", leader, "for your weights"), unsafe_allow_html=True)
k2.markdown(kpi("Weighted score", f"{view['score'].iloc[0]:.3f}", "0 to 1 scale"), unsafe_allow_html=True)
k3.markdown(kpi("Brands compared", len(r), "pass the minimum"), unsafe_allow_html=True)
k4.markdown(kpi("Tied at the top", int(r["tie_with_top"].sum()), "intervals overlap the leader"), unsafe_allow_html=True)

t1, t2, t3, t4 = st.tabs(["Ranking", "Compare brands", "Evidence", "About and limits"])

# ---------- tab 1 ----------
with t1:
    order = list(range(len(view))) if len(view) < 3 else [1, 0, 2]
    cards = []
    for rank in order:
        row = view.iloc[rank]
        cls = "pod first" if rank == 0 else "pod"
        if rank == 0:
            badge = '<span class="badge">leader</span>'
        elif row["tie_with_top"]:
            badge = '<span class="badge">tied with leader</span>'
        else:
            badge = ""
        cards.append(f'<div class="{cls}"><div class="rk">No. {rank + 1}</div>'
                     f'<div class="nm">{html.escape(str(view.index[rank]))}</div>'
                     f'<div class="sc">{row["score"]:.3f}</div>{badge}</div>')
    st.markdown('<div class="podium">' + "".join(cards) + "</div>", unsafe_allow_html=True)

    n_tie = int(r["tie_with_top"].sum())
    msg = (f"{html.escape(leader)} leads, with its strongest chosen aspect being {html.escape(str(best_aspect))}. ")
    if n_tie > 1:
        msg += f"{n_tie} brands are statistically tied at the top, so the order inside that group should not be over-read."
    else:
        msg += "No other brand is statistically tied with it."
    st.markdown(f'<div class="insight">{msg}</div>', unsafe_allow_html=True)

    fig = go.Figure(go.Bar(
        x=view["score"], y=view.index, orientation="h",
        marker_color=[ROSE if t else LAV_D for t in view["tie_with_top"]],
        text=[f"{v:.3f}" for v in view["score"]], textposition="inside", insidetextanchor="start",
        textfont=dict(color="#FFFFFF"),
        error_x=dict(type="data", symmetric=False, color=INK,
                     array=(view["hi"] - view["score"]).values,
                     arrayminus=(view["score"] - view["lo"]).values),
        hovertemplate="%{y}<br>score %{x:.3f}<extra></extra>"))
    fig.update_layout(yaxis=dict(autorange="reversed"), xaxis_title="Weighted score (bars show the approximate 95% interval)")
    st.plotly_chart(style(fig, 80 + 40 * len(view)), width='stretch')
    st.caption("Pink = statistically tied with the leader. Lavender = clearly below. "
               "The interval is a weighted average of the per-aspect intervals, so it is approximate.")

    st.subheader("Why this ranking: contribution of each aspect")
    contrib = sc.loc[view.index, chosen].mul(w, axis=1)
    fig2 = go.Figure()
    for i, a in enumerate(chosen):
        fig2.add_trace(go.Bar(x=contrib[a], y=contrib.index, orientation="h", name=a, marker_color=SEQ[i % len(SEQ)]))
    fig2.update_layout(barmode="stack", yaxis=dict(autorange="reversed"), xaxis_title="Weighted contribution to the score")
    st.plotly_chart(style(fig2, 80 + 40 * len(view)), width='stretch')

    with st.expander("Table and download"):
        st.dataframe(view.round(3), width='stretch')
        st.download_button("Download full ranking (CSV)", r.round(4).to_csv().encode("utf-8"),
                           file_name=f"ranking_{pt}.csv", mime="text/csv")

# ---------- tab 2 ----------
with t2:
    pick = st.multiselect("Brands to compare (up to 4)", list(r.index), default=list(r.index[:3]), max_selections=4)
    if pick:
        vals = sc.loc[pick, chosen].values
        rmin = max(0.0, float(vals.min()) - 0.05)
        rmax = min(1.0, float(vals.max()) + 0.05)
        rad = go.Figure()
        for i, b in enumerate(pick):
            v = sc.loc[b, chosen].tolist()
            col = SEQ[i % len(SEQ)]
            rad.add_trace(go.Scatterpolar(r=v + v[:1], theta=chosen + chosen[:1], fill="toself", name=str(b),
                                          line=dict(color=col, width=2), fillcolor=rgba(col, 0.30)))
        rad.update_layout(polar=dict(bgcolor="rgba(255,255,255,0.5)",
                                     radialaxis=dict(range=[rmin, rmax], gridcolor="rgba(59,63,107,0.15)"),
                                     angularaxis=dict(gridcolor="rgba(59,63,107,0.15)")))
        st.plotly_chart(style(rad, 480), width='stretch')
        st.caption("The radar axis is zoomed on the range of the selected brands, so differences look larger than they are.")
        heat = px.imshow(sc.loc[pick, chosen], text_auto=".2f", aspect="auto",
                         color_continuous_scale=[[0, CREAM], [0.5, LAV], [1, BLUE_D]])
        st.plotly_chart(style(heat), width='stretch')

    st.subheader("Landscape: score against evidence")
    land = r.reset_index()
    land["group"] = land["tie_with_top"].map({True: "Tied with leader", False: "Below leader"})
    fig3 = px.scatter(land, x="min_n", y="score", hover_name="brand_clean", log_x=True, color="group",
                      color_discrete_map={"Tied with leader": ROSE, "Below leader": BLUE_D},
                      labels={"min_n": "Smallest sentence count among chosen aspects"})
    fig3.update_traces(marker=dict(size=13, line=dict(width=1, color="#FFFFFF")))
    st.plotly_chart(style(fig3, 420), width='stretch')

# ---------- tab 3 ----------
with t3:
    st.subheader("How reliable is each aspect for " + pt + "?")
    ev = base.groupby("aspect").agg(precision=("precision", "first"),
                                            low_confidence=("low_confidence", "first"),
                                            brands=("brand_clean", "nunique")).reset_index().sort_values("precision")
    ev["status"] = ev["low_confidence"].map({True: "Low confidence", False: "OK"})
    fig4 = px.bar(ev, x="precision", y="aspect", orientation="h", range_x=[0, 1], color="status",
                          color_discrete_map={"OK": BLUE, "Low confidence": ROSE})
    fig4.add_vline(x=0.5, line_dash="dash", line_color=INK)
    st.plotly_chart(style(fig4, 120 + 34 * len(ev)), width='stretch')
    st.caption("Precision was measured on about 4 labeled sentences per type and aspect, "
                       "so it is a warning signal, not a precise measurement. Aspects at 0.5 or below are flagged low confidence.")
    st.dataframe(ev.drop(columns=["status"]), width='stretch')

# ---------- tab 4 ----------
with t4:
    steps = ["1. Raw data", "2. Cleaning", "3. Aspects", "4. Sentiment", "5. Brand scores", "6. Ranking", "7. Evaluation", "8. Benchmark"]
    st.markdown('<div class="chips">' + "".join(f'<span class="chip">{x}</span>' for x in steps) + "</div>",
                unsafe_allow_html=True)
    ca, cb = st.columns(2)
    f1 = go.Figure(go.Bar(x=["Stars only", "Stars + aspects"], y=[0.347, 0.352], marker_color=[BLUE, ROSE],
                          text=["0.347", "0.352"], textposition="outside"))
    f1.update_layout(title="Pooled model R2", yaxis=dict(range=[0, 0.45]))
    ca.plotly_chart(style(f1, 320), width='stretch')
    f2 = go.Figure(go.Bar(x=["Stars only", "Aspect scores"], y=[0.53, 0.52], marker_color=[BLUE, ROSE],
                          text=["0.53", "0.52"], textposition="outside"))
    f2.update_layout(title="Median Spearman per product type", yaxis=dict(range=[0, 0.7]))
    cb.plotly_chart(style(f2, 320), width='stretch')
    st.markdown("""
**Main finding**
- Aspect scores do not predict later brand ratings better than past star averages. Aspects win in 6 of 20 types.
- The aspect coefficient in the pooled model is 0.131, with a 95% interval of [-0.107, 0.346] that includes zero.
- The finding is the same in three runs (old dictionary, new dictionary, and a different sentiment threshold).

**Quality checks**
- Aspect precision: about 77% on 576 labeled sentences (labels made by an AI assistant, 4 sentences per pair).
- Human spot-check: 76% agreement on 50 aspect rows (kappa 0.21) and 82.5% on 40 sentiment rows (kappa 0.72). The reviewer was more lenient than the AI labels.
- Sentiment accuracy: 58.5% on 200 sentences, against 55.0% for a stars-only baseline.

**Limits**
- Spark runs in local mode on one 8 GB PC.
- A brand is not a model: it mixes cheap and premium products.
- Scores show what buyers say about each aspect, not measured product quality.
- Intervals reflect sampling noise only, not dictionary or sentiment errors.
- 2023 is a partial year. Labels come from one AI assistant and one human reviewer, on small samples.
""")
