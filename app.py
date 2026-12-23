import streamlit as st
import pandas as pd

st.title("Gull & Grind Sales Dashboard")

sales = pd.read_csv("data/gull_grind_daily_sales.csv", parse_dates=["date"])

# Plain-language names for the columns
measures = {
    "Total sales ($)": "total_sales",
    "Customers": "customers",
    "Coffee sales ($)": "coffee_sales",
    "Ice cream sales ($)": "ice_cream_sales",
    "Food sales ($)": "food_sales",
}

# Sidebar controls
all_stores = sorted(sales["store_name"].unique())
stores = st.sidebar.multiselect("Stores", all_stores, default=all_stores)

first_day = sales["date"].min().date()
last_day = sales["date"].max().date()
dates = st.sidebar.date_input("Date range", (pd.Timestamp("2025-01-01").date(), last_day),
                              min_value=first_day, max_value=last_day)

label = st.sidebar.selectbox("Measure", list(measures))
column = measures[label]

# Wait until both a start and an end date are picked
if len(dates) != 2:
    st.info("Pick an end date.")
    st.stop()

start, end = pd.to_datetime(dates[0]), pd.to_datetime(dates[1])

# Keep only the rows the user asked for
filtered = sales[sales["store_name"].isin(stores) & sales["date"].between(start, end)]

if filtered.empty:
    st.info("No data. Pick at least one store.")
    st.stop()

def total_up(data):
    """Return the four headline numbers for a set of rows."""
    total = data["total_sales"].sum()
    customers = data["customers"].sum()

    # Ratios use only rows where both values exist
    spend = data.dropna(subset=["total_sales", "customers"])
    staff = data.dropna(subset=["customers", "staff_hours"])
    per_customer = spend["total_sales"].sum() / spend["customers"].sum()
    per_hour = staff["customers"].sum() / staff["staff_hours"].sum()
    return total, customers, per_customer, per_hour


def change(now, before):
    """Percent change from a year earlier, or None if there is nothing to compare."""
    if pd.isna(before) or before == 0:
        return None
    return f"{(now / before - 1) * 100:+.1f}%"


st.header("Overview")

# The same dates, one year earlier
year = pd.DateOffset(years=1)
earlier = sales[sales["store_name"].isin(stores) & sales["date"].between(start - year, end - year)]
if start - year < sales["date"].min():
    earlier = earlier.iloc[0:0]  # no full earlier year, so no comparison
    st.info("No comparison: the data does not go back a full year before this range.")

now = total_up(filtered)
before = total_up(earlier)

col1, col2 = st.columns(2)
col1.metric("Total sales ($)", f"{now[0]:,.0f}", change(now[0], before[0]))
col2.metric("Customers", f"{now[1]:,.0f}", change(now[1], before[1]))
col1.metric("Sales per customer ($)", f"{now[2]:,.2f}", change(now[2], before[2]))
col2.metric("Customers per staff hour", f"{now[3]:,.1f}", change(now[3], before[3]))
st.caption("The small percentage shows the change from the same dates one year earlier.")

st.subheader("Where the stores are")
locations = pd.read_csv("data/gull_grind_stores.csv")
st.map(locations[locations["store_name"].isin(stores)], latitude="latitude", longitude="longitude")
st.caption("Each dot is one of the selected stores.")
