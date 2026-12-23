import streamlit as st
import pandas as pd 

st.title("Gull & Grind Sales Dashboard")

sales = pd.read_csv("data/gull_grind_daily_sales.csv", parse_dates=["date"])

st.write("Rows of data:", len(sales))
st.dataframe(sales.head())
