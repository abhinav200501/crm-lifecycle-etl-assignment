import pandas as pd

# Activity scoring weights
ACTIVITY_WEIGHTS = {
    "web_visit": 2,
    "email_open": 2,
    "form_submit": 8,
    "call": 10,
    "meeting": 15,
    "demo_request": 20
}


def calculate_lead_scores(leads, activities):

    # Create a copy of activities
    acts = activities.copy()

    # Assign scores to activity types
    acts["points"] = (
        acts["activity_type_clean"]
        .map(ACTIVITY_WEIGHTS)
        .fillna(0)
    )

    # Calculate total score for each lead
    scores = (
        acts.groupby("lead_id")["points"]
        .sum()
    )

    # Create a DataFrame containing all lead IDs
    result = leads[["lead_id"]].copy()

    # Assign scores to leads
    result["lead_score"] = (
        result["lead_id"]
        .map(scores)
        .fillna(0)
        .clip(upper=100)
        .astype(int)
    )

    return result