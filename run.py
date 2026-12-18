from pathlib import Path
import pandas as pd

# Import functions from src folder
from src.extract import extract_all
from src.transform import transform_all, TODAY
from src.scoring import calculate_lead_scores
from src.routing import classify_and_route
from src.load import load_outputs


# Get project root directory
ROOT = Path(__file__).resolve().parent


def run_pipeline():

    print("\n========== CRM ETL PIPELINE STARTED ==========\n")

    # ---------------------------------
    # STEP 1: EXTRACT
    # ---------------------------------

    print("STEP 1: Extracting CSV files...")

    raw = extract_all(
        ROOT / "data" / "raw"
    )

    counts = {
        f"{name}_extracted": len(df)
        for name, df in raw.items()
    }

    print("\nExtraction completed!")

    # ---------------------------------
    # STEP 2: TRANSFORM
    # ---------------------------------

    print("\nSTEP 2: Cleaning and transforming data...")

    clean = transform_all(
        raw,
        today=TODAY
    )

    counts.update(clean["counts"])

    print("\nData cleaning completed!")

    # ---------------------------------
    # STEP 3: LEAD SCORING
    # ---------------------------------

    print("\nSTEP 3: Calculating lead scores...")

    scores = calculate_lead_scores(
        clean["leads"],
        clean["activities"]
    )

    print("Lead scoring completed!")

    # ---------------------------------
    # STEP 4: CLASSIFICATION AND ROUTING
    # ---------------------------------

    print("\nSTEP 4: Classifying and routing leads...")

    lifecycle = classify_and_route(
        clean,
        scores,
        today=TODAY
    )

    counts["leads_classified"] = len(lifecycle)

    counts["leads_routed"] = lifecycle["lead_id"].nunique()

    print("Classification and routing completed!")

    # ---------------------------------
    # STEP 5: LOAD INTO SQLITE
    # ---------------------------------

    print("\nSTEP 5: Loading data into SQLite...")

    db_path = load_outputs(
        clean,
        lifecycle,
        counts,
        ROOT / "output",
        ROOT / "warehouse"
    )

    print("Data successfully loaded!")

    # ---------------------------------
    # STEP 6: DISPLAY SUMMARY
    # ---------------------------------

    print("\n========== LIFECYCLE SUMMARY ==========\n")

    summary = (
        lifecycle
        .groupby(["lifecycle_stage", "assigned_team"])
        .size()
        .reset_index(name="lead_count")
    )

    print(summary.to_string(index=False))

    print("\n========== ROW COUNTS ==========\n")

    for stage, count in counts.items():
        print(f"{stage}: {count}")

    print("\n========== FINAL RESULTS ==========")

    print(f"Total clean leads: {len(clean['leads'])}")

    print(f"Total rejected records: {len(clean['rejects'])}")

    print(f"Total routed leads: {len(lifecycle)}")

    print(f"SQLite database: {db_path}")

    print("\n========== PIPELINE COMPLETED SUCCESSFULLY ==========\n")

    return lifecycle


# Execute pipeline
if __name__ == "__main__":
    run_pipeline()