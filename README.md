# GridShift

<!-- demo -->
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gridshift-hm.streamlit.app/) · [**Live Demo**](https://gridshift-hm.streamlit.app/)

**Day-ahead battery scheduling with Python, SciPy and Streamlit**

When should a household store solar energy, buy electricity or draw from its battery? GridShift answers that question for a single day. Supply hourly estimates or explore a synthetic household, compare battery sizes and export the schedule.

[Run locally](#run-locally) · [CSV format](#csv-format) · [Optimization](#optimization) · [Deployment](#deployment) · [Source and license](#source-and-license)

## Explore the sample day

Open **Compare sizes** and select **Compare 5, 10 and 15 kWh**. These results use the [bundled day](examples/day.csv), a 4 kW power limit and 90% round-trip efficiency.

| Usable capacity | Daily grid cost | Savings vs. direct solar use |
| --- | ---: | ---: |
| No battery | €3.85 | — |
| 5 kWh | €2.11 | €1.75 |
| 10 kWh | €0.97 | €2.89 |
| 15 kWh | €0.28 | €3.57 |

On this day, adding 5 kWh of storage saves about €1.14 when moving from 5 to 10 kWh, and €0.68 when moving from 10 to 15 kWh. The model subtracts costs before rounding. For example, €3.85254 minus €0.96627 rounds to €2.89.

These figures illustrate one simulated day. They exclude battery purchase, degradation, export income, fixed fees and forecast uncertainty.

## Run locally

Use Python 3.12 from the directory containing [app.py](app.py). The dashboard runs without credentials, hardware or Home Assistant.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS and Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). Hover over the activity strip to inspect a specific hour. The hourly table and CSV include the operating mode, end-of-hour energy, unused solar and grid imports.

## CSV format

Download the sample CSV from the sidebar. Replace its 24 data rows in chronological order from 00:00 through 23:00. Use comma separators and decimal points.

| Column | Meaning |
| --- | --- |
| price_eur_kwh | Grid import price in euro per kWh |
| load_kwh | Household demand before solar, nonnegative |
| solar_kwh | Available solar generation, nonnegative |

Use one-hour intervals. Days with 23 or 25 hours need preprocessing. The app does not fetch market prices or train a forecasting model. Upload only data appropriate for the host.

## Optimization

The [solver](energy/model.py) uses mixed-integer linear programming to minimize the sum of hourly grid imports multiplied by their prices.

- Each hour balances grid imports, solar generation and discharge against demand, charging and unused solar.
- A binary variable prevents simultaneous charge and discharge. Grid charging is allowed.
- Each direction uses the square root of the round-trip efficiency. Power and usable capacity limit the energy transferred and stored.
- The battery starts and ends half full, so the comparison gives no credit for emptying the battery at the end of the day.

The baseline meets demand with solar first and discards excess generation. The dashboard only simulates schedules and sends no device commands.

## Testing

Run the [test suite](tests/test_plan.py) in the project environment with `python -m unittest discover -s tests`. It checks energy balance, operating modes, final charge, malformed inputs, dashboard controls and sample comparisons.

## Deployment

In [Streamlit Community Cloud](https://share.streamlit.io/), connect your GitHub repository, choose branch `main`, entry point `app.py` and Python 3.12. Leave secrets empty. Keep the root [requirements](requirements.txt) and [theme](.streamlit/config.toml) in Git. Verify the sample costs before sharing the URL.

After deployment, run the following from the project root in PowerShell to add a demo badge and update the repository website.

```powershell
$url = Read-Host "Paste the Streamlit app home URL"
py -3.12 scripts/link_demo.py $url
if ($LASTEXITCODE -eq 0) {
    git add README.md
    git commit -m "Link the live GridShift dashboard"
    git push
    gh repo edit --homepage $url
}
```

## Source and license

- [systems/dao](systems/dao/README.md) preserves the original Day Ahead Optimizer project by Cees van Beek, snapshot 44ae5355901e1f4fa605be33a49dab03cbfc902c. Its setup.py declares Apache 2.0. See [license text](LICENSE).

## Home Assistant

The original system has separate Docker, Home Assistant and device-control workflows. Use systems/dao as its working directory and consult its [settings guide](systems/dao/SETTINGS.md). Its nested GitHub workflows are inactive in this repository. The dashboard does not import that system or operate devices. Never commit actual credentials or household configuration.
