# Credit Direct Journey Monitoring Dashboard

An interactive Streamlit dashboard for analysing loan application performance, customer journey anomalies and lead-recovery outputs.

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the URL shown by Streamlit, normally `http://localhost:8501`.

## Project files

- `app.py` — Streamlit dashboard
- `Credit.ipynb` — historical anomaly analysis
- `Leads.ipynb` — live-feed routing process
- `fact_*.csv` and `dim_*.csv` — source data
- `outputs/` — anomaly reports and supporting output files
- `outputs/live_routing/` — batch routed leads and live-feed alerts

## Main reports

- `outputs/anomaly_report.html`
- `outputs/weekly_digest.html`
