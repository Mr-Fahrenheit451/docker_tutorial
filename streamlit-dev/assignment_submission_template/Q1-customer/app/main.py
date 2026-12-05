"""Question 1, customer dataset.

    docker compose up -d
    open http://localhost:8511
"""
import csv
from datetime import date

import altair as alt
import streamlit as st


@st.cache_data
def load(name):
    with open(f"data/orders/{name}", newline="") as f:
        return list(csv.DictReader(f))


customers = load("Customer.csv")
orders = load("CustomerOrder.csv")
items = load("Item.csv")
order_items = load("Order_Item.csv")


# Find a customer's name from their customer num
names = {}
for customer in customers:
    names[customer["Customer_Num"]] = (
        customer["Customer_FirstName"] + " " + customer["Customer_LastName"]
    )


# Find the item descriptions on each order. Several item IDs can share one
# description, so the filter works on the description.
descriptions = {}
for item in items:
    descriptions[item["Item_ID"]] = item["Item_Description"].strip()

items_by_order = {}
for line in order_items:
    number = line["Order_Num"]
    if number not in items_by_order:
        items_by_order[number] = set()
    items_by_order[number].add(descriptions[line["Item_ID"]])


# Build one clean row per order, with the values the page needs
rows = []
for order in orders:
    ordered = date.fromisoformat(order["Order_Date"])
    required = date.fromisoformat(order["Order_ReqShipDate"])
    actual = date.fromisoformat(order["Order_ActualShipDate"])
    rows.append({
        "Order": order["Order_Num"],
        "Customer": names[order["Customer_Num"]],
        "Carrier": order["Order_Carrier"].strip("* "),
        "Items": ", ".join(sorted(items_by_order.get(order["Order_Num"], []))),
        "Month": ordered.strftime("%Y-%m"),
        "Order date": ordered,
        "Required ship date": required,
        "Actual ship date": actual,
        "Days to ship": (actual - ordered).days,
        "On time": actual <= required,
    })


st.header("How does carrier performance vary over time?")
st.write(
    "Using the customer order dataset, this dashboard compares each carrier's "
    "on-time shipping rate and speed of shipping across October and November 2021."
)


# 1. The sidebar. Widgets of at least two different types, and all of them
#    change what the page shows.
st.sidebar.title("Filters")

carriers = []
for row in rows:
    if row["Carrier"] not in carriers:
        carriers.append(row["Carrier"])
carriers.sort()

order_dates = []
for row in rows:
    order_dates.append(row["Order date"])

chosen = st.sidebar.multiselect("Carrier", carriers, default=carriers)
item_names = set()
for names_on_order in items_by_order.values():
    item_names.update(names_on_order)

chosen_items = st.sidebar.multiselect(
    "Item", sorted(item_names), placeholder="All items"
)
start, end = st.sidebar.slider(
    "Order date range",
    min_value=min(order_dates),
    max_value=max(order_dates),
    value=(min(order_dates), max(order_dates)),
    format="MMM D",
)


# Keep rows that match all filters. With no item selected, every order passes;
# otherwise an order passes if it contains at least one of the selected items.
shown = []
for row in rows:
    if row["Carrier"] in chosen:
        if start <= row["Order date"] <= end:
            on_order = items_by_order.get(row["Order"], set())
            if not chosen_items or on_order.intersection(chosen_items):
                shown.append(row)

if not shown:
    st.warning("No orders match these filters. Please choose a different carrier or item, or widen the dates.")
    st.stop()


def on_time_rate(group):
    on_time = 0
    for row in group:
        if row["On time"]:
            on_time = on_time + 1
    return 100 * on_time / len(group)


def average_days(group):
    total = 0
    for row in group:
        total = total + row["Days to ship"]
    return total / len(group)


# 2. Three metrics, which change when the sidebar changes.
a, b, c = st.columns(3)
a.metric("Orders", len(shown))
b.metric("On-time shipping rate", f"{on_time_rate(shown):.0f}%")
c.metric("Average days to ship", f"{average_days(shown):.1f}")


# Group filtered orders by month, carrier
groups = {}
for row in shown:
    #key = (row["Carrier"])
    key = (row["Month"], row["Carrier"])
    if key not in groups:
        groups[key] = []
    groups[key].append(row)

chart_rows = []
for key in sorted(groups):
    #carrier = key
    month, carrier = key
    group = groups[key]
    chart_rows.append({
        "Month": month,
        "Carrier": carrier,
        "Orders": len(group),
        "On-time rate (%)": round(on_time_rate(group), 1),
        "Average days to ship": round(average_days(group), 1),
    })


# 3. The two measures of performance, one per tab.
tab_one, tab_two = st.tabs(["On-time rate", "Shipping speed"])

tab_one.subheader("On-time shipping rate by month")
tab_one.write("This chart includes optional sorting by item")
tab_one.write("")

# "layered" gives each bar the carrier's full width, without adding the months'
# percentages together.
tab_one.bar_chart(
    chart_rows,
    x="Carrier",
    y="On-time rate (%)",
    color="Carrier",
    stack="layered",
)
tab_one.caption(
    "Each carrier's months are drawn on top of one another. A carrier with no "
    "visible bar was either 0% on time or had no matching orders. The table "
    "below lists the individual orders."
)

tab_two.subheader("Average days from order to shipment")
# A zero average makes a bar with no height, so every bar also gets a value
# label. That way a 0.0 is still visible on the chart.
base = alt.Chart(alt.Data(values=chart_rows)).encode(
    x=alt.X("Month:N", axis=alt.Axis(labelAngle=0)),
    xOffset="Carrier:N",
    y=alt.Y("Average days to ship:Q"),
    color="Carrier:N",
    tooltip=["Month:N", "Carrier:N", "Orders:Q", "Average days to ship:Q"],
)
bars = base.mark_bar()
labels = base.mark_text(baseline="bottom", dy=-3).encode(
    text=alt.Text("Average days to ship:Q", format=".1f")
)
tab_two.altair_chart(bars + labels)
tab_two.caption(
    "A label of 0.0 means every order shipped the same day. A carrier with no "
    "label had no matching orders that month."
)


# 4. The rows behind the charts, hidden until the user asks.
with st.expander("Show the data behind these charts"):
    #st.write("Summary by month and carrier (the values plotted above)")
    #st.dataframe(chart_rows, width="stretch", hide_index=True)
    #st.write("Individual orders matching the filters")
    st.dataframe(shown, width="stretch", hide_index=True)
