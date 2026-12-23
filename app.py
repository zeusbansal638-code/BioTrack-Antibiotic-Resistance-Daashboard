import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="BioTrack",
    page_icon="🧬",
    layout="wide"
)

# ---------------- DESIGN ----------------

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
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #cce4e8;
}
[data-testid="stSidebar"] {
    background-color: #e0f2f1;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.title("🧬 BioTrack")
st.subheader("Antimicrobial Resistance Intelligence Dashboard")

st.write(
    "Explore WHO antimicrobial resistance indicators, "
    "national reporting patterns and implementation progress."
)

st.info(
    "Research prototype using WHO AMR indicator data. "
    "The indicators shown here describe national AMR "
    "coordination and reporting, not bacterial resistance percentages."
)

# ---------------- FILE LOCATIONS ----------------

DATA_DIR = Path(__file__).parent / "data"

CSV_PATH = DATA_DIR / "AMR Data (pivoted).csv"
EXCEL_PATH = DATA_DIR / "AMR Metadata.xlsx"

# ---------------- LOAD DATA ----------------

try:
    raw_df = pd.read_csv(CSV_PATH)
    metadata = pd.read_excel(
        EXCEL_PATH,
        sheet_name="Classifications"
    )

except Exception as e:
    st.error(f"Unable to load WHO files: {e}")
    st.write("Check that both files are inside the data folder.")
    st.stop()

raw_df.columns = raw_df.columns.str.strip()
metadata.columns = metadata.columns.str.strip()

# ---------------- VALIDATE ----------------

required = [
    "Measure code",
    "COUNTRY_REGION",
    "YES_NO",
    "EVIDENCE_LEVEL_AMR",
    "PROPORTION_CATEGORICAL"
]

if not set(required).issubset(raw_df.columns):
    st.error("WHO dataset is missing required columns.")
    st.write(raw_df.columns.tolist())
    st.stop()

metadata_required = [
    "Measure code",
    "Measure name",
    "Category",
    "Classification"
]

if not set(metadata_required).issubset(metadata.columns):
    st.error("Metadata sheet is missing required columns.")
    st.write(metadata.columns.tolist())
    st.stop()

# ---------------- MERGE METADATA ----------------

df = raw_df.merge(
    metadata,
    on="Measure code",
    how="left"
)

# ---------------- YEAR CONVERSION ----------------

year_columns = [
    col for col in df.columns
    if str(col).isdigit() and len(str(col)) == 4
]

if not year_columns:
    st.error("No year columns found in WHO dataset.")
    st.stop()

long_df = df.melt(
    id_vars=[
        col for col in df.columns
        if col not in year_columns
    ],
    value_vars=year_columns,
    var_name="Year",
    value_name="Reported value"
)

long_df["Year"] = pd.to_numeric(
    long_df["Year"],
    errors="coerce"
)

long_df = long_df.dropna(subset=["Year"])
long_df["Year"] = long_df["Year"].astype(int)

# ---------------- SIDEBAR ----------------

st.sidebar.title("🔬 Research Controls")
st.sidebar.caption("WHO AMR Dataset")

years = st.sidebar.multiselect(
    "Select Year",
    sorted(long_df["Year"].unique()),
    default=sorted(long_df["Year"].unique())
)

countries = st.sidebar.multiselect(
    "Select Country Code",
    sorted(long_df["COUNTRY_REGION"].dropna().unique()),
    default=sorted(long_df["COUNTRY_REGION"].dropna().unique())
)

categories = st.sidebar.multiselect(
    "Select Category",
    sorted(long_df["Category"].dropna().unique()),
    default=sorted(long_df["Category"].dropna().unique())
)

measures = st.sidebar.multiselect(
    "Select Measure",
    sorted(long_df["Measure code"].dropna().unique()),
    default=sorted(long_df["Measure code"].dropna().unique())
)

# ---------------- FILTER DATA ----------------

filtered = long_df[
    long_df["Year"].isin(years)
    & long_df["COUNTRY_REGION"].isin(countries)
    & long_df["Category"].isin(categories)
    & long_df["Measure code"].isin(measures)
].copy()

reported = filtered.dropna(
    subset=["Reported value"]
).copy()

if filtered.empty:
    st.warning("No records match your selected filters.")
    st.stop()

# ---------------- OVERVIEW ----------------

st.header("📊 Research Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Records",
    f"{len(filtered):,}"
)

col2.metric(
    "Reported Records",
    f"{len(reported):,}"
)

col3.metric(
    "Countries",
    filtered["COUNTRY_REGION"].nunique()
)

col4.metric(
    "AMR Indicators",
    filtered["Measure code"].nunique()
)

st.caption(
    "Reported records exclude missing values. "
    "Reported values retain their original WHO coding."
)

# ---------------- TABS ----------------

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Trends",
    "🌍 Country Analysis",
    "📋 Dataset",
    "ℹ️ About"
])

# ---------------- TRENDS ----------------

with tab1:

    st.header("WHO Reporting Trends")

    if reported.empty:
        st.warning("No reported values available for these filters.")

    else:
        yearly = (
            reported.groupby("Year")
            .size()
            .reset_index(name="Reported Records")
        )

        fig = px.line(
            yearly,
            x="Year",
            y="Reported Records",
            markers=True,
            title="Reported AMR Indicator Records Over Time",
            color_discrete_sequence=["#087f8c"]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        category_data = (
            reported.groupby("Category")
            .size()
            .reset_index(name="Reported Records")
        )

        fig2 = px.bar(
            category_data,
            x="Category",
            y="Reported Records",
            color="Category",
            title="Reported Records by AMR Category"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

# ---------------- COUNTRY ANALYSIS ----------------

with tab2:

    st.header("Country-wise Analysis")

    if reported.empty:
        st.warning("No reported values available.")

    else:
        country_data = (
            reported.groupby("COUNTRY_REGION")
            .size()
            .reset_index(name="Reported Records")
            .sort_values(
                "Reported Records",
                ascending=False
            )
        )

        fig3 = px.bar(
            country_data,
            x="COUNTRY_REGION",
            y="Reported Records",
            title="Reported AMR Indicators by Country",
            color="Reported Records",
            color_continuous_scale="Teal"
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )

        st.subheader("Indicator Details")

        st.dataframe(
            reported[
                [
                    "COUNTRY_REGION",
                    "Measure code",
                    "Measure name",
                    "Reported value",
                    "Year"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

# ---------------- DATASET ----------------

with tab3:

    st.header("WHO Research Dataset")

    st.write(
        "Explore the original WHO fields alongside "
        "their corresponding indicator descriptions."
    )

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    csv = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇ Download Filtered Dataset",
        data=csv,
        file_name="biotrack_who_data.csv",
        mime="text/csv"
    )

# ---------------- ABOUT ----------------

with tab4:

    st.header("About BioTrack")

    st.write("""
    BioTrack is a student-led biotechnology and
    bioinformatics research project.

    It uses WHO antimicrobial resistance indicator
    data to explore national AMR coordination,
    policy development, reporting and implementation.
    """)

    st.subheader("Data Source")

    st.write(
        "WHO antimicrobial resistance indicator dataset "
        "and accompanying classification metadata."
    )

    st.subheader("Technologies Used")

    st.write("""
    - Python
    - Streamlit
    - Pandas
    - Plotly
    - WHO AMR data
    - Excel metadata
    """)

    st.warning(
        "This dashboard is an educational research tool. "
        "Reported indicator values should not be interpreted "
        "as clinical resistance percentages."
    )

# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "BioTrack | Biotechnology Research & Data Intelligence"
)