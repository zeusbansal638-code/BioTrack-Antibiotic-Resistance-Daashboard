import streamlit as st
import pandas as pd
import requests
import plotly.express as px

st.set_page_config(
    page_title="BioTrack",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 BioTrack")
st.subheader("Live WHO Resistance Dashboard")

API = "https://ghoapi.azureedge.net/api"
CODE = "GASP_ISOLATESDSR_PROPORTION"

@st.cache_data(ttl=3600)
def load_data():
    records = []
    skip = 0

    while True:
        response = requests.get(
            f"{API}/{CODE}",
            params={"$top": 1000, "$skip": skip},
            timeout=60
        )
        response.raise_for_status()
        batch = response.json()["value"]
        records.extend(batch)

        if len(batch) < 1000:
            break

        skip += len(batch)

    return pd.DataFrame(records)

try:
    df = load_data()

    if df.empty:
        st.warning("No WHO records available.")
        st.stop()

    st.success("Connected to WHO data")

    df = df[df["SpatialDimType"] == "COUNTRY"]

    c1, c2 = st.columns(2)
    c1.metric("WHO Records", len(df))
    c2.metric("Countries", df["SpatialDim"].nunique())

    countries = sorted(
        df["SpatialDim"].dropna().unique()
    )

    selected = st.selectbox(
        "Select Country", countries
    )

    filtered = df[
        df["SpatialDim"] == selected
    ]

    st.subheader("Country Resistance Analysis")

    st.dataframe(filtered)

    st.download_button(
        "Download Country Data",
        filtered.to_csv(index=False),
        "biotrack_country.csv",
        "text/csv"
    )

    st.caption(
        "Source: WHO GHO API. "
        "For research and educational use."
    )

except Exception as e:
    st.error(f"WHO data error: {e}")
    # -------- INTERACTIVE RESISTANCE GRAPH --------

if "filtered" in locals() and not filtered.empty:

    st.subheader("📈 Resistance Trends")

    graph_data = filtered.copy()

    if {"TimeDim", "NumericValue", "Dim1"}.issubset(graph_data.columns):

        graph_data["NumericValue"] = pd.to_numeric(
            graph_data["NumericValue"], errors="coerce"
        )

        graph_data = graph_data.dropna(
            subset=["TimeDim", "NumericValue", "Dim1"]
        )

        if not graph_data.empty:

            antibiotic = st.selectbox(
                "Select Antibiotic",
                sorted(graph_data["Dim1"].unique())
            )

            graph_data = graph_data[
                graph_data["Dim1"] == antibiotic
            ]

            fig = px.line(
                graph_data.sort_values("TimeDim"),
                x="TimeDim",
                y="NumericValue",
                color="SpatialDim",
                markers=True,
                title="Country-wise Resistance Trends",
                labels={
                    "TimeDim": "Year",
                    "NumericValue": "WHO reported value",
                    "SpatialDim": "Country"
                }
            )

            fig.update_layout(
                xaxis_title="Year",
                yaxis_title="WHO reported value",
                hovermode="closest",
                template="plotly_white"
            )

            st.plotly_chart(fig, width="stretch")

        else:
            st.warning("No numeric records available.")

    else:
        st.warning("Required graph columns are unavailable.")
        # -------- DATA VERIFICATION --------

if "graph_data" in locals() and not graph_data.empty:
    st.subheader("WHO Data Verification")

    st.dataframe(
        graph_data[
            ["SpatialDim", "TimeDim", "Dim1", "NumericValue"]
        ],
        width="stretch"
    )