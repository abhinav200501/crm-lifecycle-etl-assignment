
from pathlib import Path
import pandas as pd

# Names of all five input files
FILES = [
    "leads",
    "activities",
    "opportunities",
    "orders",
    "tickets"
]


def extract_all(raw_dir: Path) -> dict:
    """
    Extract all five CRM CSV files.

    Parameters:
        raw_dir: Location of the raw CSV files.

    Returns:
        Dictionary containing five DataFrames.
    """

    data = {}

    for name in FILES:

        file_path = raw_dir / f"{name}.csv"

        # Check whether file exists
        if not file_path.exists():
            raise FileNotFoundError(
                f"File not found: {file_path}"
            )

        # Read CSV while preserving IDs and phone numbers
        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        data[name] = df

        print(f"Extracted {name}: {len(df)} rows")

    return data
