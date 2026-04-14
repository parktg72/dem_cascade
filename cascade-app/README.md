# Dementia Cascade of Care — Desktop App

Research desktop application for analyzing the Dementia Cascade of Care in South Korea using NHIS nationwide population-based data.

## Architecture

```
Electron shell
  └── spawns Python FastAPI (localhost:8765)
       └── React frontend (http://localhost:5173 in dev)
```

## Requirements

- Python 3.12+
- Node.js 18+
- SAP HANA DB access (hdbcli — obtain from SAP)

## Setup

```bash
# Python backend
cd cascade-app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend && npm install

# Root (Electron)
cd .. && npm install
```

## Development

```bash
# Start backend
source .venv/bin/activate
uvicorn backend.main:app --port 8765 --reload

# Start frontend (separate terminal)
cd frontend && npm run dev
```

## Data Directory

All extracted data is stored at `~/cascade_data/`:
- `cohort/` — Monthly cohort files (BFC = POPULATION_MM + HHDV_DSES_YY)
- `claims/` — Monthly claims (tbgjme20/30/40/60)
- `checkup/` — Health checkup data (G1EQ 2002-2017, G1E+GQ 2018+)
- `death/` — Death records
- `ltc/` — Long-term care data
- `output/` — Analysis output packages

## Research Protocol

Study: The Dementia Cascade of Care in South Korea — A Nationwide Population-Based Study Using the NHIS Database

Target journals: JAMA, The Lancet
