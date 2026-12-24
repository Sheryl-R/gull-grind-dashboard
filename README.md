# Gull & Grind Sales Dashboard

## What the app does
It lets you explore daily sales for the five Gull & Grind stores from 2022 to 2025, and see a sales forecast for 2026. No coding is needed.

To run it:

    pip install -r requirements.txt
    streamlit run app.py

## How to use each page
The dashboard is one scrolling page. Use the sidebar to choose stores, a date range and a measure.

- **Overview:** total sales, customers, sales per customer and customers per staff hour, compared with a year earlier, plus a store map.
- **Trends:** the chosen measure by day, week or month, with one line per store.
- **Patterns:** the average open day by weekday, month, holiday, festival or Brock session.
- **Weather:** how a store's measure moves with temperature, and rainy compared with dry days.
- **Efficiency:** spending per customer, customers per staff hour, and promotion days compared with ordinary days on the same weekday.
- **About the data:** closed days and missing values.
- **2026 forecast:** 2025 actual sales beside the 2026 forecast, with sliders and menus to try a different summer.

## Forecast method and model fit
Each store has its own regression on weekday, month, holiday, festival, Brock session, promotion, temperature and rain. The model predicts the logarithm of sales, so each effect works like a percentage.

- Downtown uses data from October 2024, after its sales level dropped.
- Niagara Falls uses 2025 only, because it is new.
- The other three stores use 2023 to 2025 with a growth trend, held at its end-of-2025 level for 2026.
- 2026 assumes typical weather: the 2022 to 2025 average for that time of year.
- Days a store is closed are forecast as zero.
- Prices rise 3% from April 1, 2026. It is added once, and no further growth is projected.

R-squared (share of day-to-day variation in log sales that the model explains):

| Store | R-squared |
| --- | --- |
| Downtown St. Catharines | 0.82 |
| Port Dalhousie Waterfront | 0.93 |
| Niagara-on-the-Lake | 0.94 |
| Brock University Campus | 0.96 |
| Niagara Falls | 0.96 |

R-squared describes fit to past data. It does not guarantee the same accuracy in 2026.

The forecast is saved in `forecast_2026.csv`. To rebuild it, run `python forecast.py`.

## Closed days and missing values
Closed days are recorded as zeros. Averages use open days only. Missing values are left blank, not treated as zero. Each model leaves out days missing sales or weather. Totals skip missing values, so they may be slightly low. The About the data section lists the counts.

## AI-use statement
I used Claude (Anthropic; model configured as claude-sonnet-5-6) in this project. It wrote most of the code and drafted this README, chose and tested the forecast method, explained the steps and commands, and helped me fix errors. I ran the app in GitHub Codespaces and saved the work to GitHub.