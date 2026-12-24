import streamlit as st
import pandas as pd

from forecast import show_forecast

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


st.header("Trends")
period = st.radio("Show totals by", ["Day", "Week", "Month"], index=2, horizontal=True)
rule = {"Day": "D", "Week": "W", "Month": "MS"}[period]

# One column per store, then add up by day, week or month
trend = filtered.pivot_table(index="date", columns="store_name", values=column, aggfunc="sum")
trend = trend.resample(rule).sum()

st.subheader(f"{label} by {period.lower()}")
st.line_chart(trend, x_label="Date", y_label=label)
st.caption("Each line is one store; higher means more. The first and last week may be partial.")


# Averages use open days only: a closed day is not a slow day
open_days = filtered[filtered["open"] == 1]
if open_days.empty:
    st.info("The selected stores were closed for these dates.")
    st.stop()

st.header("Patterns")
pattern = st.selectbox("Compare by", ["Day of week", "Month", "Holiday", "Festival", "Brock calendar"])
if pattern == "Day of week":
    groups = open_days["date"].dt.day_name()
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
elif pattern == "Month":
    groups = open_days["date"].dt.month_name()
    order = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
else:
    name = {"Holiday": "holiday", "Festival": "event", "Brock calendar": "brock_session"}[pattern]
    groups = open_days[name].fillna("Ordinary day").str.replace("_", " ")
    order = sorted(groups.unique())

averages = open_days.groupby(groups)[column].mean()
averages = averages.reindex([item for item in order if item in averages.index])
st.subheader(f"Average {label} by {pattern.lower()}")
st.bar_chart(averages, x_label=pattern, y_label=label, sort=False)
st.caption("Each bar is the average for one store on one open day. Taller means busier.")

st.header("Weather")
weather_store = st.selectbox("Store for weather", stores)
low, high = st.slider("Daily high temperature (°C)", -30, 45, (-30, 45))
one_store = open_days[(open_days["store_name"] == weather_store)
                      & open_days["temp_high_c"].between(low, high)]

st.subheader(f"{label} and temperature: {weather_store}")
st.scatter_chart(one_store, x="temp_high_c", y=column,
                 x_label="Daily high (°C)", y_label=label)
st.caption("Each dot is one open day. A rising cloud of dots means warmer days bring more.")

rain = one_store["precip_mm"].dropna().gt(0).map({True: "Rain or snow", False: "Dry"})
rain_average = one_store.loc[rain.index].groupby(rain)[column].mean()
st.subheader(f"Rainy or snowy days compared with dry days: {weather_store}")
st.bar_chart(rain_average, x_label="Weather", y_label=label)
st.caption("Each bar is the average for one open day.")

st.header("Efficiency")
monthly = open_days.dropna(subset=["total_sales", "customers", "staff_hours"])
monthly = monthly.groupby(["store_name", pd.Grouper(key="date", freq="MS")])[
    ["total_sales", "customers", "staff_hours"]].sum()
monthly["per_customer"] = monthly["total_sales"] / monthly["customers"]
monthly["per_hour"] = monthly["customers"] / monthly["staff_hours"]

st.subheader("Sales per customer by month")
st.line_chart(monthly["per_customer"].unstack("store_name"),
              x_label="Month", y_label="Sales per customer ($)")
st.caption("Higher means each customer spends more.")

st.subheader("Customers per staff hour by month")
st.line_chart(monthly["per_hour"].unstack("store_name"),
              x_label="Month", y_label="Customers per staff hour")
st.caption("Higher means each paid hour serves more customers.")

promo_store = st.selectbox("Store for promotions", stores)
promo = open_days[open_days["store_name"] == promo_store]
promo = promo.pivot_table(index=promo["date"].dt.dayofweek, columns="promo",
                          values="total_sales", aggfunc="mean")
promo = promo.rename(index=dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])),
                     columns={0: "Ordinary day", 1: "Promotion day"})
st.subheader(f"Promotion and ordinary days on the same weekday: {promo_store}")
st.bar_chart(promo, x_label="Day of week", y_label="Average total sales ($)",
             stack=False, sort=False)
st.caption("Compare the two bars for each day. A taller promotion bar means sales were higher.")

st.header("About the data")
closed = int((sales["open"] == 0).sum())
missing = sales.isna().sum()
missing = missing[[c for c in ["temp_high_c", "precip_mm", "weather", "customers", "coffee_sales",
                               "ice_cream_sales", "food_sales", "total_sales", "staff_hours"]
                   if missing[c] > 0]]
names = {"temp_high_c": "Temperature", "precip_mm": "Rain or snow", "weather": "Weather",
         "customers": "Customers", "coffee_sales": "Coffee sales",
         "ice_cream_sales": "Ice cream sales", "food_sales": "Food sales",
         "total_sales": "Total sales", "staff_hours": "Staff hours"}
st.write(f"Closed store-days in the data (all stores, all years): {closed}")
st.write("Missing values:")
st.dataframe(missing.rename(index=names).rename("Missing days"))
st.write("Averages use open days only. Missing values are left blank, not counted as zero. "
         "Averages and ratios skip them, so totals may be slightly low.")


show_forecast(stores)
