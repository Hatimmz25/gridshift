import pandas as pd
import streamlit as st
from energy.model import example, solve

st.set_page_config(page_title="GridShift", layout="wide")
st.html("""
<style>
.block-container{max-width:1250px;padding:4rem 4% 2rem}
.gs{border-radius:18px;padding:25px 30px;color:#dcefea;background:repeating-radial-gradient(ellipse at 95% 185%,transparent 0 22px,#74efc126 23px 24px,transparent 25px 30px),linear-gradient(110deg,#102837,#08544e)}
.gs h1{color:white;font-size:38px;letter-spacing:-1.6px;padding:5px 0}
.gs small{font-weight:700;letter-spacing:2px;color:#95ead0}
[data-testid="stMetric"]{background:white;border-radius:15px}
[data-testid="stMetricValue"]{font-weight:700;letter-spacing:-1px}
.slots{display:grid;grid-template-columns:repeat(24,1fr);gap:3px}
.slot{border-radius:4px;height:26px}
.ticks{display:flex;justify-content:space-between;color:#456071;font-size:12px;margin-top:5px}
.key{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;margin-bottom:9px}
</style>
<div class="gs"><small>DAY-AHEAD BATTERY PLANNER</small><h1>GridShift</h1>
Compare grid costs and see when your battery charges, discharges or stays idle.</div>
""")
with st.sidebar:
    st.header("Energy profile")
    file = st.file_uploader("24 hourly readings · CSV", type="csv")
    st.download_button("Download sample CSV", example().to_csv(index=False), "sample.csv",
                       on_click="ignore", width="stretch")
    st.divider()
    st.header("Battery settings")
    capacity = st.slider("Usable capacity (kWh)", 1, 30, 10)
    power = st.slider("Power limit (kW)", 1, 12, 4)
    efficiency = st.slider("Round-trip efficiency (%)", 70, 100, 90)
    st.caption(f"Start and end charge · {capacity/2:g} kWh (50%)")
    st.caption("Simulation only. No device control, export revenue or battery wear costs.")

try:
    data = pd.read_csv(file) if file else example()
    plan = solve(data, capacity, power, efficiency/100)
except (ValueError, TypeError, OverflowError) as error:
    st.error(f"Could not build a plan. {error}")
    st.stop()

st.caption(("Uploaded CSV" if file else "Synthetic household profile") +
           f"  ·  24 hours  ·  {plan.load_kwh.sum():.1f} kWh demand  ·  {plan.solar_kwh.sum():.1f} kWh solar")
base = plan.base_kwh @ plan.price_eur_kwh
cost = plan.grid_kwh @ plan.price_eur_kwh
for col, label, amount in zip(st.columns(3), ["Without battery", "With battery", "Modeled savings"],
                               [base, cost, base-cost]):
    col.metric(label, f"€{amount:.2f}", border=True)

def mode(net):
    return "Charge" if net > 1e-6 else "Discharge" if net < -1e-6 else "Idle"

net = plan.charge_kwh - plan.discharge_kwh
colors = {"Charge":"#08776A", "Discharge":"#C45F22", "Idle":"#D9E2E7"}
labels = net.map(mode)
st.subheader("Battery activity")
legend = "".join(f'<span><span style="color:{color}">■</span> {name} · {(labels==name).sum()} h</span>'
                 for name,color in colors.items())
slots = "".join(f'<div class="slot" style="background:{colors[label]}" title="{h:02}:00 · {label} · {abs(net.iloc[h]):.2f} kWh"></div>'
                for h,label in enumerate(labels))
ticks = "".join(f"<span>{h:02}:00</span>" for h in range(0,25,4))
st.html(f'<div class="key">{legend}</div><div class="slots">{slots}</div><div class="ticks">{ticks}</div>')
a,b,c,d = st.tabs(["Grid imports","Battery","Compare sizes","Hourly plan"])
hourly = plan.set_index("hour")
with a:
    st.line_chart(hourly[["base_kwh","grid_kwh"]].set_axis(["Without battery","With battery"],axis=1),
                  color=["#B65A27","#08776A"],y_label="Grid imports (kWh)",height=260)
    st.line_chart(hourly.price_eur_kwh, color="#485DAC", y_label="Price (€/kWh)", height=180)
with b:
    st.caption("Charging is positive. Discharging is negative.")
    st.bar_chart(net.rename("Net energy (kWh)").rename_axis("hour"),color="#08776A",height=220)
    st.line_chart(hourly.stored_kwh,y_label="Stored energy at hour end (kWh)",height=220)
with c:
    st.caption("Compare the same day, power limit and efficiency. Each battery starts and ends half full.")
    if st.button("Compare 5, 10 and 15 kWh"):
        rows = []
        for size in sorted({5,10,15,capacity}):
            try:
                trial = plan if size == capacity else solve(data,size,power,efficiency/100)
            except ValueError as error:
                st.warning(f"{size} kWh · {error}")
                continue
            bill = trial.grid_kwh @ trial.price_eur_kwh
            rows.append({"Capacity":f"{size} kWh","Grid cost":f"€{bill:.2f}","Savings":f"€{base-bill:.2f}"})
        st.dataframe(pd.DataFrame(rows),hide_index=True)
        st.caption("Savings use full precision before rounding. Equipment costs are excluded.")
with d:
    st.dataframe(plan.assign(activity=labels).round(4),hide_index=True)
st.download_button("Download hourly plan",plan.assign(activity=labels).round(6).to_csv(index=False),
                   "gridshift.csv","text/csv",type="primary",on_click="ignore")
st.caption("Results depend on the supplied prices, demand and solar estimates. GridShift does not forecast them.")
