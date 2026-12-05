"""Question 2, the three charts.

    docker compose up -d
    open http://localhost:8513

All three charts use the orders dataset to answer one question:
how has the type of item ordered changed over time?
"""
# I'm using orders datasets, because exploring the reactor
# dataset by runs in Q1 didn't show any interesting trends
import csv

import streamlit as st


@st.cache_data
def load(name):
    with open(f"data/orders/{name}", newline="") as f:
        return list(csv.DictReader(f))


orders = load("CustomerOrder.csv")
items = load("Item.csv")
order_items = load("Order_Item.csv")

# Look up the date of each order and the type of each item.
order_dates = {}
for order in orders:
    order_dates[order["Order_Num"]] = order["Order_Date"]

item_types = {}
for item in items:
    item_types[item["Item_ID"]] = item["Item_Description"]

# One sale per order line: when it was ordered, what type, and how many.
sales = []
for line in order_items:
    if line["Order_Num"] in order_dates and line["Item_ID"] in item_types:
        sales.append({
            "Date": order_dates[line["Order_Num"]],
            "Type": item_types[line["Item_ID"]],
            "Quantity": int(line["Item_Qty"]),
        })

# The list of item types that were ordered, each one only once.
types = []
for sale in sales:
    if sale["Type"] not in types:
        types.append(sale["Type"])
types.sort()

st.title("Question 2: Three Charts")
st.write("How has the type of item ordered changed over time?")

st.sidebar.subheader("Filters")
chosen = st.sidebar.multiselect("Item type", types, default=types)
group_by = st.sidebar.selectbox("Group dates by", ["Month", "Year"])

# Dates look like 2021-11-19, so the first 7 characters are the month
# and the first 4 are the year.
if group_by == "Month":
    length = 7
else:
    length = 4

# Keep the sales that match the filter.
filtered = []
for sale in sales:
    if sale["Type"] in chosen:
        filtered.append(sale)

if len(filtered) == 0:
    st.warning("No sales to show. Pick at least one item type in the sidebar.")
    st.stop()

# Add up the quantity for each (period, type) pair, each period, and each type.
pair_totals = {}
period_totals = {}
type_totals = {}
for sale in filtered:
    period = sale["Date"][:length]
    name = sale["Type"]
    quantity = sale["Quantity"]
    pair_totals[(period, name)] = pair_totals.get((period, name), 0) + quantity
    period_totals[period] = period_totals.get(period, 0) + quantity
    type_totals[name] = type_totals.get(name, 0) + quantity

# One row for every period and type, using 0 when nothing was ordered.
time_rows = []
for period in sorted(period_totals):
    for name in chosen:
        quantity = pair_totals.get((period, name), 0)
        time_rows.append({
            "Period": period,
            "Type": name,
            "Quantity": quantity,
            "Share (%)": round(100 * quantity / period_totals[period], 1),
        })

left, right = st.columns(2)
left.metric("Total units ordered", sum(type_totals.values()))
right.metric("Item types shown", len(type_totals))


st.header("1. Over time")
st.write("How many units of each item type were ordered in each period?")
st.caption("Dataset: orders (CustomerOrder, Order_Item and Item).")

tab_chart, tab_data = st.tabs(["Chart", "Raw data"])
tab_chart.line_chart(time_rows, x="Period", y="Quantity", color="Type")
tab_data.dataframe(time_rows, width="stretch")


st.header("2. Comparing categories")
st.write("Which item types were ordered the most across all periods?")
st.caption("Dataset: orders (CustomerOrder, Order_Item and Item).")

category_rows = []
for name in type_totals:
    category_rows.append({"Type": name, "Quantity": type_totals[name]})

st.bar_chart(category_rows, x="Type", y="Quantity")


st.header("3. Your own chart")
st.write("How has each item type's share of all units ordered changed over time?")
st.caption(
    "Dataset: orders (CustomerOrder, Order_Item and Item). "
    "Shares are of the item types selected in the sidebar."
)

st.bar_chart(time_rows, x="Period", y="Share (%)", color="Type")
