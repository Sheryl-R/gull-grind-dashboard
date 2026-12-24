"""Forecast 2026 sales with one regression for each store.

Run `python forecast.py` to save forecast_2026.csv.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st

PRICE_RISE_DATE = pd.Timestamp("2026-04-01")
PRICE_RISE = 1.03
CATEGORIES = ["holiday", "event", "brock_session"]

# Downtown (S01) stepped down in autumn 2024 and Niagara Falls (S05) is new,
# so only their recent history is used and no growth trend is fitted.
HISTORY_START = {"S01": "2024-10-01", "S02": "2023-01-01", "S03": "2023-01-01",
                 "S04": "2023-01-01", "S05": "2025-01-01"}
STORES_WITH_TREND = ["S02", "S03", "S04"]

FORMULA = ("np.log(total_sales) ~ C(date.dt.dayofweek) + C(date.dt.month) + C(holiday)"
           " + C(event) + C(brock_session) + promo + temp_high_c + rain")


def prepare(data):
    """Fill blank holiday and event names and add a time column in years."""
    data = data.copy()
    data["holiday"] = data["holiday"].fillna("None")
    data["event"] = data["event"].fillna("None")
    data["years"] = (data["date"] - pd.Timestamp("2025-01-01")).dt.days / 365
    return data


def load_data():
    sales = pd.read_csv("data/gull_grind_daily_sales.csv", parse_dates=["date"])
    calendar = pd.read_csv("data/gull_grind_calendar_2026.csv", parse_dates=["date"])
    sales = prepare(sales)
    sales["rain"] = sales["precip_mm"].gt(0).astype(float).where(sales["precip_mm"].notna())
    return sales, prepare(calendar)


def fit_models(sales):
    """Fit one regression per store, using open days with complete values."""
    models, histories = {}, {}
    for store, start in HISTORY_START.items():
        history = sales[(sales["store_id"] == store) & (sales["date"] >= start)
                        & (sales["open"] == 1) & (sales["total_sales"] > 0)]
        history = history.dropna(subset=["total_sales", "temp_high_c", "rain"])
        formula = FORMULA + (" + years" if store in STORES_WITH_TREND else "")
        models[store] = smf.ols(formula, data=history).fit()
        histories[store] = history
    return models, histories


def typical_weather(sales):
    """Average temperature and chance of rain for each day of the year, 2022-2025."""
    daily = sales.drop_duplicates("date")
    typical = daily.groupby(daily["date"].dt.dayofyear)[["temp_high_c", "rain"]].mean()
    return typical.rolling(15, center=True, min_periods=1).mean()


def make_forecast(sales, calendar, models, histories, warmer=0.0, summer_rain="Typical"):
    typical = typical_weather(sales)
    future = calendar.copy()
    day = future["date"].dt.dayofyear
    future["temp_high_c"] = day.map(typical["temp_high_c"])
    future["rain"] = day.map(typical["rain"])

    # Weather "what if" for June, July and August
    summer = future["date"].dt.month.isin([6, 7, 8])
    future.loc[summer, "temp_high_c"] += warmer
    if summer_rain != "Typical":
        future.loc[summer, "rain"] = 1.0 if summer_rain == "Every day" else 0.0

    # Hold growth at the level reached at the end of 2025
    future["years"] = 1.0
    future["forecast_total_sales"] = 0.0

    for store, model in models.items():
        rows = future[(future["store_id"] == store) & (future["open"] == 1)].copy()
        # A holiday or event the model has never seen is treated as the usual case
        for column in CATEGORIES:
            known = histories[store][column]
            rows.loc[~rows[column].isin(known), column] = known.mode()[0]
        future.loc[rows.index, "forecast_total_sales"] = np.exp(model.predict(rows))

    future.loc[future["date"] >= PRICE_RISE_DATE, "forecast_total_sales"] *= PRICE_RISE
    return future


@st.cache_resource
def setup():
    sales, calendar = load_data()
    models, histories = fit_models(sales)
    return sales, calendar, models, histories


def show_forecast(stores):
    """Draw the forecast section of the dashboard."""
    sales, calendar, models, histories = setup()

    st.header("2026 forecast")
    warmer = st.slider("Summer temperature compared with typical (°C)", -5.0, 5.0, 0.0, 0.5)
    summer_rain = st.selectbox("Summer rain or snow", ["Typical", "Never", "Every day"])
    future = make_forecast(sales, calendar, models, histories, warmer, summer_rain)

    actual = sales[sales["store_name"].isin(stores) & (sales["date"].dt.year == 2025)]
    chosen = future[future["store_name"].isin(stores)]
    table = pd.DataFrame({
        "2025 actual": actual.groupby(actual["date"].dt.month)["total_sales"].sum(),
        "2026 forecast": chosen.groupby(chosen["date"].dt.month)["forecast_total_sales"].sum(),
    })

    st.subheader("Monthly sales: 2025 actual and 2026 forecast")
    st.line_chart(table, x_label="Month (1 = January)", y_label="Total sales ($)")
    st.caption("Compare the two lines month by month for the selected stores.")
    st.dataframe(table.round(0).rename_axis("Month"))
    st.metric("Forecast total for 2026 ($)", f"{table['2026 forecast'].sum():,.0f}")

    st.subheader("How well does the model fit?")
    names = sales.drop_duplicates("store_id").set_index("store_id")["store_name"]
    fit = pd.DataFrame({"Store": [names[s] for s in models],
                        "R-squared": [round(m.rsquared, 2) for m in models.values()]})
    st.dataframe(fit, hide_index=True)
    st.write("R-squared is the share of day-to-day ups and downs in sales (on a percentage scale) "
             "that the model explains. Closer to 1 is better.")
    st.write("Price increase: the forecast holds business at its end-of-2025 level and then adds 3% "
             "from April 1, 2026. No further growth trend is projected, so the increase is counted once.")


if __name__ == "__main__":
    sales, calendar = load_data()
    models, histories = fit_models(sales)
    result = make_forecast(sales, calendar, models, histories)
    result[["date", "store_id", "forecast_total_sales"]].to_csv(
        "forecast_2026.csv", index=False, float_format="%.2f", date_format="%Y-%m-%d")
    print("Saved forecast_2026.csv with", len(result), "rows")
