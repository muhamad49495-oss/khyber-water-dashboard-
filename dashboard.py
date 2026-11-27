import os
import glob
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Khyber Pure Water - Sales Dashboard",
    page_icon="💧",
    layout="wide",
)

DATASET_NAME = "Khyber_Pure_Water_Sales_700_Realtime_Clean (1).xlsx"


def find_dataset():
    here = os.path.dirname(os.path.abspath(__file__))
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    search_dirs = [here, desktop, os.getcwd()]
    for d in search_dirs:
        candidate = os.path.join(d, DATASET_NAME)
        if os.path.isfile(candidate):
            return candidate
    for d in search_dirs:
        matches = glob.glob(os.path.join(d, "*Khyber*Water*Sales*.xlsx"))
        if matches:
            return matches[0]
    return None


@st.cache_data(show_spinner="Loading dataset...")
def load_data(path):
    df = pd.read_excel(path, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in ["Quantity", "Price_Per_Bottle", "Total_Amount", "Delivery_Time_Min"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["Customer_Type", "Area", "Bottle_Size", "Payment_Method", "Season"]:
        df[col] = df[col].astype("string").str.strip()
    df = df.dropna(subset=["Date", "Total_Amount"])
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    df["MonthStart"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


def main():
    path = find_dataset()
    if path is None:
        st.error(
            "Dataset not found. Place the Excel file in the project folder or on the Desktop."
        )
        st.stop()

    df = load_data(path)

    st.title("💧 Khyber Pure Water (Pvt) Ltd – Peshawar")
    st.subheader("Sales Performance Analysis Dashboard")
    st.caption(f"Source: {os.path.basename(path)}  |  Records: {len(df):,}")

    areas = sorted(df["Area"].dropna().unique().tolist())
    cust_types = sorted(df["Customer_Type"].dropna().unique().tolist())
    bottle_sizes = sorted(df["Bottle_Size"].dropna().unique().tolist())
    payments = sorted(df["Payment_Method"].dropna().unique().tolist())
    seasons = sorted(df["Season"].dropna().unique().tolist())

    with st.sidebar:
        st.header("🔎 Filters")
        sel_areas = st.multiselect("Area", areas, default=areas)
        sel_cust = st.multiselect("Customer Type", cust_types, default=cust_types)
        sel_bottle = st.multiselect("Bottle Size", bottle_sizes, default=bottle_sizes)
        sel_pay = st.multiselect("Payment Method", payments, default=payments)
        sel_season = st.multiselect("Season", seasons, default=seasons)
        st.markdown("---")
        if st.button("Reset filters"):
            sel_areas, sel_cust, sel_bottle = areas, cust_types, bottle_sizes
            sel_pay, sel_season = payments, seasons

    mask = (
        df["Area"].isin(sel_areas)
        & df["Customer_Type"].isin(sel_cust)
        & df["Bottle_Size"].isin(sel_bottle)
        & df["Payment_Method"].isin(sel_pay)
        & df["Season"].isin(sel_season)
    )
    d = df[mask]

    if d.empty:
        st.warning("No data matches the selected filters.")
        st.stop()

    total_sales = d["Total_Amount"].sum()
    total_orders = len(d)
    avg_order = d["Total_Amount"].mean()
    avg_delivery = d["Delivery_Time_Min"].mean()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Total Sales (PKR)", f"{total_sales:,.0f}")
    c2.metric("📦 Total Orders", f"{total_orders:,}")
    c3.metric("🧾 Avg Order Value (PKR)", f"{avg_order:,.0f}")
    c4.metric(
        "🚚 Avg Delivery (min)",
        "N/A" if pd.isna(avg_delivery) else f"{avg_delivery:,.1f}",
    )

    st.markdown("---")

    left, right = st.columns(2)

    with left:
        monthly = d.groupby("MonthStart", as_index=False)["Total_Amount"].sum()
        fig = px.line(
            monthly,
            x="MonthStart",
            y="Total_Amount",
            markers=True,
            title="📈 Monthly Sales Trend",
        )
        fig.update_layout(xaxis_title="Month", yaxis_title="Sales (PKR)")
        st.plotly_chart(fig, use_container_width=True)

        area_sales = (
            d.groupby("Area", as_index=False)["Total_Amount"].sum().sort_values(
                "Total_Amount", ascending=False
            )
        )
        fig = px.bar(
            area_sales,
            x="Area",
            y="Total_Amount",
            title="📍 Sales by Area",
            color="Total_Amount",
        )
        fig.update_layout(xaxis_title="Area", yaxis_title="Sales (PKR)", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        bottle = (
            d.groupby("Bottle_Size", as_index=False)["Quantity"].sum().sort_values(
                "Quantity", ascending=False
            )
        )
        fig = px.bar(
            bottle,
            x="Bottle_Size",
            y="Quantity",
            title="🍶 Bottle Size Demand (Units)",
            color="Quantity",
        )
        fig.update_layout(
            xaxis_title="Bottle Size", yaxis_title="Units", showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

        season = (
            d.groupby("Season", as_index=False)["Total_Amount"].sum().sort_values(
                "Total_Amount", ascending=False
            )
        )
        fig = px.bar(
            season,
            x="Season",
            y="Total_Amount",
            title="🌦️ Seasonal Sales Analysis",
            color="Season",
        )
        fig.update_layout(
            xaxis_title="Season", yaxis_title="Sales (PKR)", showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        cust = d.groupby("Customer_Type", as_index=False)["Total_Amount"].sum()
        fig = px.pie(
            cust,
            names="Customer_Type",
            values="Total_Amount",
            hole=0.4,
            title="👥 Sales by Customer Type",
        )
        st.plotly_chart(fig, use_container_width=True)

        pay = d.groupby("Payment_Method", as_index=False)["Total_Amount"].sum()
        fig = px.bar(
            pay,
            x="Payment_Method",
            y="Total_Amount",
            title="💳 Payment Method Analysis",
            color="Payment_Method",
        )
        fig.update_layout(
            xaxis_title="Payment Method",
            yaxis_title="Sales (PKR)",
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)

        deliv = (
            d.dropna(subset=["Delivery_Time_Min"])
            .groupby("Area", as_index=False)["Delivery_Time_Min"]
            .mean()
            .sort_values("Delivery_Time_Min", ascending=False)
        )
        fig = px.bar(
            deliv,
            x="Area",
            y="Delivery_Time_Min",
            title="⏱️ Avg Delivery Time by Area",
            color="Delivery_Time_Min",
        )
        fig.update_layout(
            xaxis_title="Area", yaxis_title="Avg Minutes", showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

        pay_count = d.groupby("Payment_Method", as_index=False)["Order_ID"].count()
        fig = px.donut(
            pay_count,
            names="Payment_Method",
            values="Order_ID",
            title="🧮 Order Count by Payment Method",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    with st.expander("🔍 View filtered data"):
        st.dataframe(d, use_container_width=True)


if __name__ == "__main__":
    main()