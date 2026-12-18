# CRM Lifecycle ETL Pipeline

## Project Overview

This project implements an end-to-end CRM Lifecycle ETL pipeline.

The objective is to clean raw CRM data, identify each lead's position in the customer lifecycle, calculate lead scores, and assign leads to the appropriate business teams.

The pipeline uses Python, Pandas and SQLite.

## Project Structure

```text
crm_lifecycle_etl/
│
├── data/raw/              # Five original CRM CSV files
├── docs/
│   ├── DATA_DICTIONARY.md
│   ├── decision.md
│   ├── lifecycle_design.md
│   └── operations.md
├── src/
│   ├── extract.py
│   ├── transform.py
│   ├── scoring.py
│   ├── routing.py
│   └── load.py
├── tests/
│   └── test_pipeline.py
├── sql/
│   └── analytics.sql
├── output/                # Generated CSV outputs
├── warehouse/             # SQLite database
├── run.py
├── run_analytics.py
└── requirements.txt
```

## Technologies Used

- Python
- Pandas
- SQLite
- SQL
- Pytest

## Setup Instructions

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the ETL pipeline

```bash
python run.py
```

This executes the complete pipeline:

- Extracts the five CRM CSV files.
- Cleans and validates data.
- Removes duplicate leads and maintains child relationships.
- Quarantines invalid records with rejection reasons.
- Calculates activity-based lead scores.
- Classifies leads into lifecycle stages.
- Assigns teams and priorities.
- Loads cleaned data into SQLite.
- Generates team-specific work queues and row-count reports.

### 3. Run automated tests

```bash
python -m pytest -v
```

The tests validate data cleaning, routing rules and pipeline idempotency.

### 4. Run SQL analytics

```bash
python run_analytics.py
```

This executes five SQL analytics queries against the SQLite warehouse.

## Lifecycle Stages

The pipeline classifies leads into the following stages:

- At Risk
- Renewal
- Onboarding
- Active Customer
- Opportunity
- Lost
- Dormant
- SQL
- MQL
- New Lead

Each lead is assigned exactly one lifecycle stage, one team, a priority and a routing reason.

## Warehouse

The SQLite warehouse is generated at:

`warehouse/crm_warehouse.db`

It contains relational tables for leads, activities, opportunities, orders, tickets, rejects, lifecycle classifications and pipeline run logs.

## Generated Outputs

The `output/` directory contains:

- One work-queue CSV for each of the nine teams.
- `all_leads_routed.csv`
- `rejects.csv`
- `row_counts.csv`

## Reproducibility

The pipeline uses 16 November 2026 as its fixed reference date to ensure reproducible lifecycle and renewal calculations.

The loading process uses a full-refresh approach so repeated executions with the same input data produce consistent results.

## Documentation

- `docs/lifecycle_design.md` – Lifecycle stages, ownership and precedence.
- `docs/decisions.md` – Business assumptions and technical trade-offs.
- `docs/operations.md` – Production execution, monitoring and rule versioning.
