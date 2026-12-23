import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Website configuration
st.set_page_config(
    page_title="BioTrack",
    page_icon="🧬",
    layout="wide"
)

# Website styling
st.markdown("""
<style>
.stApp {
    background-color: #f3f8fa;
}
h1 {
    color: #087f8c;
}
h2, h3 {
    color: #164e63;
}
[data-testid="stMetric"] {
    background-color: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #cce4e8;
    box-shadow: 0px 3px 8px #00000010;
}
[data-testid="stSidebar"] {
    background-color: #e0f2f1;
}
</style>
""", unsafe_allow_html=True)

# Website heading
st.title("🧬 BioTrack")
st.subheader("Antibiotic Resistance Dashboard")

st.write(
    "Explore and analyse antimicrobial resistance "
    "patterns through interactive visualisations."
)

st.info(
    "Educational research prototype. "
    "The included dataset is synthetic, not real surveillance data."
)

# Load biological dataset
DATA_PATH = Path(__file__).parent / "data" / "amr_data.csv"

# Sidebar
st.sidebar.title("🔬 Research Controls")

uploaded = st.sidebar.file_uploader(
    "Upload your own CSV dataset",
    type=["csv"]
)

try:
    if uploaded is not None:
        df = pd.read_csv(uploaded)
    else:
        df = pd.read_csv(DATA_PATH)

except Exception as e:
    st.error(f"Unable to load dataset: {e}")
    st.stop()

# Validate dataset
required = [
    "Year", "Country", "Bacteria",
    "Antibiotic", "Tested", "Resistant"
]

if not set(required).issubset(df.columns):
    st.error("Dataset is missing required columns.")
    st.stop()

for col in ["Year", "Tested", "Resistant"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=required)

df = df[
    (df["Tested"] > 0) &
    (df["Resistant"] >= 0) &
    (df["Resistant"] <= df["Tested"])
].copy()

if df.empty:
    st.warning("No valid records found.")
    st.stop()

# Calculate resistance percentage
df["Resistance %"] = (
    df["Resistant"] / df["Tested"] * 100
).round(2)

# Sidebar filters
st.sidebar.header("Filter Dataset")

years = st.sidebar.multiselect(
    "Select Year",
    sorted(df["Year"].unique()),
    default=sorted(df["Year"].unique())
)

countries = st.sidebar.multiselect(
    "Select Country",
    sorted(df["Country"].unique()),
    default=sorted(df["Country"].unique())
)

bacteria = st.sidebar.multiselect(
    "Select Bacteria",
    sorted(df["Bacteria"].unique()),
    default=sorted(df["Bacteria"].unique())
)

antibiotics = st.sidebar.multiselect(
    "Select Antibiotic",
    sorted(df["Antibiotic"].unique()),
    default=sorted(df["Antibiotic"].unique())
)

# Apply filters
filtered = df[
    df["Year"].isin(years) &
    df["Country"].isin(countries) &
    df["Bacteria"].isin(bacteria) &
    df["Antibiotic"].isin(antibiotics)
]

if filtered.empty:
    st.warning("No data matches your filters.")
    st.stop()

# Dashboard statistics
total_tested = filtered["Tested"].sum()
total_resistant = filtered["Resistant"].sum()

resistance_rate = (
    total_resistant / total_tested
) * 100

st.header("📊 Research Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Tested", f"{total_tested:,}")
col2.metric("Resistant", f"{total_resistant:,}")
col3.metric("Resistance Rate", f"{resistance_rate:.1f}%")
col4.metric("Countries", filtered["Country"].nunique())

st.caption(
    "Pooled resistance = resistant isolates / "
    "tested isolates × 100. Comparability depends on data source."
)

# Dashboard tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Trends",
    "🦠 Comparisons",
    "📋 Dataset",
    "ℹ️ About"
])

# Function for grouped analysis
def calculate_rate(data, group):
    result = data.groupby(
        group, as_index=False
    )[["Tested", "Resistant"]].sum()

    result["Resistance %"] = (
        result["Resistant"] /
        result["Tested"] * 100
    ).round(2)

    return result

# Trend analysis
with tab1:
    st.header("Resistance Trend")

    trend = calculate_rate(filtered, "Year")

    fig = px.line(
        trend,
        x="Year",
        y="Resistance %",
        markers=True,
        title="Antibiotic Resistance Over Time",
        color_discrete_sequence=["#087f8c"]
    )

    fig.update_yaxes(range=[0, 100])

    st.plotly_chart(
        fig, use_container_width=True
    )

    country_data = calculate_rate(
        filtered, ["Year", "Country"]
    )

    fig2 = px.line(
        country_data,
        x="Year",
        y="Resistance %",
        color="Country",
        markers=True,
        title="Country-wise Resistance Trends"
    )

    fig2.update_yaxes(range=[0, 100])

    st.plotly_chart(
        fig2, use_container_width=True
    )

# Comparison analysis
with tab2:
    st.header("Bacteria and Antibiotic Analysis")

    bacteria_data = calculate_rate(
        filtered, "Bacteria"
    )

    fig3 = px.bar(
        bacteria_data,
        x="Bacteria",
        y="Resistance %",
        color="Bacteria",
        title="Resistance by Bacteria"
    )

    fig3.update_yaxes(range=[0, 100])

    st.plotly_chart(
        fig3, use_container_width=True
    )

    antibiotic_data = calculate_rate(
        filtered, "Antibiotic"
    )

    fig4 = px.bar(
        antibiotic_data,
        x="Antibiotic",
        y="Resistance %",
        color="Antibiotic",
        title="Resistance by Antibiotic"
    )

    fig4.update_yaxes(range=[0, 100])

    st.plotly_chart(
        fig4, use_container_width=True
    )

    # Heatmap
    heatmap_data = calculate_rate(
        filtered, ["Bacteria", "Antibiotic"]
    )

    matrix = heatmap_data.pivot(
        index="Bacteria",
        columns="Antibiotic",
        values="Resistance %"
    )

    fig5 = px.imshow(
        matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        zmin=0,
        zmax=100,
        title="Resistance Heatmap"
    )

    st.plotly_chart(
        fig5, use_container_width=True
    )

# Dataset section
with tab3:
    st.header("Research Dataset")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    csv = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇ Download Filtered Dataset",
        data=csv,
        file_name="biotrack_results.csv",
        mime="text/csv"
    )

# About section
with tab4:
    st.header("About BioTrack")

    st.write("""
    BioTrack is a student bioinformatics project
    designed to explore antimicrobial resistance
    through statistical analysis and visualisation.
    """)

    st.subheader("Scientific Principle")

    st.latex(
        r"Resistance\% = "
        r"\frac{Resistant}{Tested}\times100"
    )

    st.subheader("Technologies Used")

    st.write("""
    - Python
    - Streamlit
    - Pandas
    - Plotly
    - CSV datasets
    """)

    st.warning(
        "For educational research only. "
        "Not intended for diagnosis or treatment."
    )

st.divider()

st.caption(
    "BioTrack | Medical Biotechnology Research Project"
)
