import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

CSV = r"C:\electronics_project\clean\brand_scores_final.csv"
st.set_page_config(page_title="Brand Recommender", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 1.5rem;}
div[data-testid="stMetric"] {background: rgba(120,140,200,0.12); border-radius: 12px; padding: 12px 16px;}
</style>""", unsafe_allow_html=True)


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
st.title("Brand Recommender")
st.caption("Built with Spark on 13.8M Amazon Electronics reviews. Scores come from sentence-level sentiment about each aspect.")

# ---------- sidebar ----------
st.sidebar.header("Your priorities")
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

c1, c2, c3, c4 = st.columns(4)
c1.metric("Top brand", str(view.index[0]))
c2.metric("Weighted score", f"{view['score'].iloc[0]:.3f}")
c3.metric("Brands compared", len(r))
c4.metric("Group at the top (tied)", int(r["tie_with_top"].sum()))

t1, t2, t3, t4 = st.tabs(["Ranking", "Compare brands", "Evidence", "About and limits"])

# ---------- tab 1 ----------
with t1:
    fig = go.Figure(go.Bar(
        x=view["score"], y=view.index, orientation="h",
        marker_color=["#4F8BF9" if t else "#8892b0" for t in view["tie_with_top"]],
        error_x=dict(type="data", symmetric=False,
                     array=(view["hi"] - view["score"]).values,
                     arrayminus=(view["score"] - view["lo"]).values),
        hovertemplate="%{y}<br>score %{x:.3f}<extra></extra>"))
    fig.update_layout(height=80 + 38 * len(view), yaxis=dict(autorange="reversed"),
                      xaxis_title="Weighted score (bars show the approximate 95% interval)",
                      margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Blue = statistically tied with the leader. Grey = clearly below. "
               "The interval is a weighted average of the per-aspect intervals, so it is approximate.")
    st.dataframe(view.round(3), use_container_width=True)

# ---------- tab 2 ----------
with t2:
    pick = st.multiselect("Brands to compare (up to 4)", list(r.index), default=list(r.index[:3]), max_selections=4)
    if pick:
        vals_all = sc.loc[pick, chosen].values
        rmin = max(0.0, float(vals_all.min()) - 0.05)
        rmax = min(1.0, float(vals_all.max()) + 0.05)
        rad = go.Figure()
        for b in pick:
            v = sc.loc[b, chosen].tolist()
            rad.add_trace(go.Scatterpolar(r=v + v[:1], theta=chosen + chosen[:1], fill="toself", name=str(b), opacity=0.6))
        rad.update_layout(polar=dict(radialaxis=dict(range=[rmin, rmax])), height=480)
        st.plotly_chart(rad, use_container_width=True)
        st.caption("The radar axis is zoomed on the range of the selected brands, so differences look larger than they are.")
        heat = px.imshow(sc.loc[pick, chosen], text_auto=".2f", aspect="auto", color_continuous_scale="Blues")
        st.plotly_chart(heat, use_container_width=True)
    st.subheader("Landscape: score against evidence")
    land = r.reset_index()
    fig3 = px.scatter(land, x="min_n", y="score", hover_name="brand_clean", log_x=True,
                      color="tie_with_top", labels={"min_n": "Smallest sentence count among chosen aspects"})
    st.plotly_chart(fig3, use_container_width=True)

# ---------- tab 3 ----------
with t3:
    st.subheader("How reliable is each aspect for " + pt + "?")
    ev = base.groupby("aspect").agg(precision=("precision", "first"),
                                    low_confidence=("low_confidence", "first"),
                                    brands=("brand_clean", "nunique")).reset_index().sort_values("precision")
    fig4 = px.bar(ev, x="precision", y="aspect", orientation="h", range_x=[0, 1], color="low_confidence")
    fig4.add_vline(x=0.5, line_dash="dash")
    st.plotly_chart(fig4, use_container_width=True)
    st.caption("Precision was measured on about 4 labeled sentences per type and aspect, "
               "so it is a warning signal, not a precise measurement. Aspects at 0.5 or below are flagged low confidence.")
    st.dataframe(ev, use_container_width=True)

# ---------- tab 4 ----------
with t4:
    st.markdown("""
**Data and pipeline**
- 13.8M Amazon Electronics reviews (2023 release), about 360,000 products, 20 product types analysed.
- Spark steps: cleaning, aspect extraction by keyword dictionary, sentence sentiment, brand scores, evaluation.
- Spark runs in local mode on one 8 GB PC.

**Main finding**
- Aspect scores do not predict later brand ratings better than past star averages.
- Median Spearman per type: 0.53 for stars and 0.52 for aspects. Aspects win in 6 of 20 types.
- Pooled model R2: 0.347 for stars only and 0.352 with aspects. The aspect coefficient is 0.131, with a 95% interval of [-0.107, 0.346] that includes zero.
- The finding is the same in three runs (old dictionary, new dictionary, and a different sentiment threshold).

**Quality checks**
- Aspect precision: about 77% on 576 labeled sentences (labels made by an AI assistant, 4 sentences per pair).
- Human spot-check: 76% agreement on 50 aspect rows (kappa 0.21) and 82.5% on 40 sentiment rows (kappa 0.72). The reviewer was more lenient than the AI labels.
- Sentiment accuracy: 58.5% on 200 sentences, against 55.0% for a stars-only baseline.

**Limits**
- A brand is not a model: it mixes cheap and premium products.
- Scores show what buyers say about each aspect, not measured product quality.
- Intervals reflect sampling noise only, not dictionary or sentiment errors.
- 2023 is a partial year. Labels come from one AI assistant and one human reviewer, on small samples.
""")
