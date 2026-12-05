"""Question 1, reactor dataset.

    docker compose up -d
    open http://localhost:8512
"""
import sys

import streamlit as st

sys.path.insert(0, "data")
from load_reactor import load_reactor          # noqa: E402

# Each reading is a dictionary:
#   {"Timestamp_min": 0, "Reactor_Temp_C": 85.0,
#    "Pressure_atm": 3.2, "Reactor_Run_ID": "1"}
readings = load_reactor("data/reactor_sample_5k.csv")

runs = []
temperatures = []
for reading in readings:
    if reading["Reactor_Run_ID"] not in runs:
        runs.append(reading["Reactor_Run_ID"])
    temperatures.append(reading["Reactor_Temp_C"])
runs.sort(key=int)


st.header("How does temperature vary with respect to pressure across runs?")
st.write("This dashboard will investigate the relationship between temperature and pressure in a chemical reactor. Use the filters on the sidebar to select specific runs and adjust the temperature range to visualize how these variables interact.")

# 1. The sidebar. Two widgets of different types, and both must change what
#    the page shows.
st.sidebar.title("Filters")
chosen = st.sidebar.multiselect("Runs", runs, default=runs[:3])
low, high = st.sidebar.slider(
    "Temperature range (°C)",
    min(temperatures),
    max(temperatures),
    (min(temperatures), max(temperatures)),
)


# Keep the rows that match the sidebar.
shown = []
for reading in readings:
    if reading["Reactor_Run_ID"] in chosen:
        if low <= reading["Reactor_Temp_C"] <= high:
            shown.append(reading)

# With no rows there is nothing to average or draw.
if len(shown) == 0:
    st.warning("No readings match. Choose a run or widen the temperature range.")
    st.stop()


# 2. At least three metrics, and they must change when the sidebar changes.
total_temp = 0
total_pressure = 0
for reading in shown:
    total_temp = total_temp + reading["Reactor_Temp_C"]
    total_pressure = total_pressure + reading["Pressure_atm"]

a, b, c = st.columns(3)
a.metric("Readings", len(shown))
b.metric("Average temperature (°C)", round(total_temp / len(shown), 2))
c.metric("Average pressure (atm)", round(total_pressure / len(shown), 2))


# 3. Lay the charts out in columns or tabs.
tab_one, tab_two = st.tabs(["Temperature vs pressure", "Averages by run"])

# A chart takes a list of dictionaries. Build the rows first, then draw.
# One row per selected run, holding that run's averages.
average_rows = []
for run in runs:
    count = 0
    run_temp = 0
    run_pressure = 0
    for reading in shown:
        if reading["Reactor_Run_ID"] == run:
            count = count + 1
            run_temp = run_temp + reading["Reactor_Temp_C"]
            run_pressure = run_pressure + reading["Pressure_atm"]
    if count > 0:
        average_rows.append({
            # zfill adds 0 to 1 to make 01, eg, so the runs sort properly
            "Run": run.zfill(2),
            "Temperature (°C)": run_temp / count,
            "Pressure (atm)": run_pressure / count,
        })

tab_one.subheader("Run averages")
tab_one.scatter_chart(average_rows, x = "Pressure (atm)", y = "Temperature (°C)",
                      color = "Run")
tab_one.caption("Each point is the average of one run. Colour shows the run.")

# A second chart with every reading from one or two of the selected runs.
shown_runs = []
for row in average_rows:
    shown_runs.append(row["Run"])

tab_one.subheader("All readings for one or two runs")
compared = tab_one.multiselect("Runs to compare (up to 2)", shown_runs,
                               default = shown_runs[:1], max_selections = 2)

point_rows = []
for reading in shown:
    if reading["Reactor_Run_ID"].zfill(2) in compared:
        point_rows.append({
            "Run": reading["Reactor_Run_ID"].zfill(2),
            "Pressure (atm)": reading["Pressure_atm"],
            "Temperature (°C)": reading["Reactor_Temp_C"],
        })

if len(compared) == 0:
    tab_one.info("Choose a run to see its readings.")
else:
    tab_one.scatter_chart(point_rows, x = "Pressure (atm)", y= "Temperature (°C)",
                          color = "Run")
    tab_one.caption("Each point is one reading. Colour shows the run.")

fahrenheit_rows = []
for row in average_rows:
    fahrenheit_rows.append({
        "Run": row["Run"],
        "Temperature (°F)": row["Temperature (°C)"] * 9 / 5 + 32,
    })

# The two temperature charts sit side by side, with pressure below them.
left, right = tab_two.columns(2)
left.subheader("Average temperature (°C)")
left.bar_chart(average_rows, x = "Run", y = "Temperature (°C)", color = "Red")
right.subheader("Average temperature (°F)")
right.bar_chart(fahrenheit_rows, x = "Run", y ="Temperature (°F)", color = "Orange") 
#I don't get Celcius, so this is better
tab_two.subheader("Average pressure")
tab_two.bar_chart(average_rows, x = "Run", y = "Pressure (atm)", color = "Blue")


# 4. The rows behind one chart, hidden until the user asks.
with st.expander("Show the data behind the charts"):
    st.dataframe(average_rows, width = "stretch", hide_index=True)
