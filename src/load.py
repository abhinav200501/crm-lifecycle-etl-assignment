import sqlite3
import pandas as pd

from pathlib import Path


# Team names and corresponding output filenames
TEAM_FILES = {

    "Inside Sales": "inside_sales.csv",

    "Enterprise Sales": "enterprise_sales.csv",

    "Customer Success": "customer_success.csv",

    "Service": "service.csv",

    "Renewals": "renewals.csv",

    "Win-back": "win_back.csv",

    "Account Management": "account_management.csv",

    "Marketing Nurture": "marketing_nurture.csv",

    "Reactivation": "reactivation.csv"

}


def load_outputs(
    data,
    lifecycle,
    counts,
    output_dir,
    warehouse_dir
):

    # Create output folders if they don't exist
    output_dir = Path(output_dir)
    warehouse_dir = Path(warehouse_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    warehouse_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # SQLite database location
    db_path = warehouse_dir / "crm_warehouse.db"

    # -----------------------------
    # 1. CONNECT TO SQLITE
    # -----------------------------

    with sqlite3.connect(db_path) as con:

        # Start database transaction
        con.execute("BEGIN")

        # Tables to rebuild
        tables = [
            "leads",
            "activities",
            "opportunities",
            "orders",
            "tickets",
            "lead_lifecycle",
            "rejects",
            "run_log"
        ]

        # Remove previous tables
        for table in tables:

            con.execute(
                f'DROP TABLE IF EXISTS "{table}"'
            )

        # -----------------------------
        # 2. LOAD CLEANED DATA
        # -----------------------------

        for table in [
            "leads",
            "activities",
            "opportunities",
            "orders",
            "tickets",
            "rejects"
        ]:

            data[table].to_sql(
                table,
                con,
                if_exists="replace",
                index=False
            )

        # Load lifecycle classification
        lifecycle.to_sql(
            "lead_lifecycle",
            con,
            if_exists="replace",
            index=False
        )

        # -----------------------------
        # 3. STORE ROW COUNTS
        # -----------------------------

        log_df = pd.DataFrame([
            {
                "stage": key,
                "row_count": value
            }
            for key, value in counts.items()
        ])

        log_df.to_sql(
            "run_log",
            con,
            if_exists="replace",
            index=False
        )

        # Commit transaction
        con.commit()

    # -----------------------------
    # 4. GENERATE MAIN OUTPUTS
    # -----------------------------

    lifecycle.to_csv(
        output_dir / "all_leads_routed.csv",
        index=False
    )

    data["rejects"].to_csv(
        output_dir / "rejects.csv",
        index=False
    )

    log_df.to_csv(
        output_dir / "row_counts.csv",
        index=False
    )

    # -----------------------------
    # 5. GENERATE TEAM QUEUES
    # -----------------------------

    for team, filename in TEAM_FILES.items():

        # Filter records belonging to this team
        team_data = lifecycle[
            lifecycle["assigned_team"] == team
        ]

        # Export team-specific CSV
        team_data.to_csv(
            output_dir / filename,
            index=False
        )

        print(
            f"{team}: {len(team_data)} leads"
        )

    print("\nData successfully loaded into SQLite!")

    print(f"Database location: {db_path}")

    return db_path