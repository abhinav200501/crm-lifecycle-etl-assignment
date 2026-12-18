from datetime import date
import pandas as pd

TODAY = date(2026, 11, 16)


def classify_and_route(data, scores, today=TODAY):

    leads = data["leads"].copy()

    # Attach lead scores
    leads = leads.merge(
        scores,
        on="lead_id",
        how="left"
    )

    activities = data["activities"]
    opportunities = data["opportunities"]
    orders = data["orders"]
    tickets = data["tickets"]

    results = []

    for _, lead in leads.iterrows():

        lead_id = lead["lead_id"]

        score = int(lead["lead_score"])

        # Get all records belonging to this lead
        lead_tickets = tickets[
            tickets["lead_id"] == lead_id
        ]

        lead_orders = orders[
            orders["lead_id"] == lead_id
        ]

        lead_opportunities = opportunities[
            opportunities["lead_id"] == lead_id
        ]

        lead_activities = activities[
            activities["lead_id"] == lead_id
        ]

        # -----------------------------
        # 1. CHECK HIGH-SEVERITY TICKETS
        # -----------------------------

        high_tickets = lead_tickets[
            (lead_tickets["severity_clean"] == "high") &
            (lead_tickets["status_clean"].isin(
                ["open", "pending", "escalated"]
            ))
        ]

        # -----------------------------
        # 2. CHECK UPCOMING RENEWALS
        # -----------------------------

        renewal = False

        if not lead_orders.empty:

            end_dates = pd.to_datetime(
                lead_orders["contract_end_date_clean"]
            ).dt.date

            renewal = any(
                0 <= (end_date - today).days <= 90
                for end_date in end_dates
            )

        # -----------------------------
        # 3. CHECK RECENT ORDERS
        # -----------------------------

        recent_order = False

        if not lead_orders.empty:

            order_dates = pd.to_datetime(
                lead_orders["order_date_clean"]
            ).dt.date

            recent_order = any(
                0 <= (today - order_date).days <= 30
                for order_date in order_dates
            )

        has_order = not lead_orders.empty

        # -----------------------------
        # 4. CHECK OPPORTUNITIES
        # -----------------------------

        active_opportunities = lead_opportunities[
            lead_opportunities["stage_clean"].isin(
                ["qualification", "proposal", "negotiation"]
            )
        ]

        lost_opportunities = lead_opportunities[
            lead_opportunities["stage_clean"] == "closed lost"
        ]

        # -----------------------------
        # 5. OTHER LEAD INFORMATION
        # -----------------------------

        status = lead["lead_status_clean"]

        company_size = pd.to_numeric(
            lead["company_size_clean"],
            errors="coerce"
        )

        # Business assumption:
        # Enterprise = 500 or more employees
        is_enterprise = (
            pd.notna(company_size)
            and company_size >= 500
        )

        # -----------------------------
        # 6. CHECK DORMANCY
        # -----------------------------

        if not lead_activities.empty:

            last_activity = pd.to_datetime(
                lead_activities["activity_date_clean"]
            ).max().date()

        else:

            last_activity = pd.Timestamp(
                lead["created_date_clean"]
            ).date()

        dormant = (
            (today - last_activity).days > 90
        )

        # -----------------------------
        # 7. LIFECYCLE CLASSIFICATION
        # -----------------------------

        if not high_tickets.empty:

            stage = "At Risk"
            team = "Service"
            priority = "P1"

            reason = (
                "Customer has high-severity open support tickets"
            )

        elif renewal:

            stage = "Renewal"
            team = "Renewals"
            priority = "P1"

            reason = (
                "Contract expires within the next 90 days"
            )

        elif recent_order:

            stage = "Onboarding"
            team = "Customer Success"
            priority = "P1"

            reason = (
                "Customer has purchased a subscription recently"
            )

        elif has_order:

            stage = "Active Customer"
            team = "Account Management"
            priority = "P2"

            reason = (
                "Customer has at least one valid order"
            )

        elif not active_opportunities.empty:

            stage = "Opportunity"

            if is_enterprise:
                team = "Enterprise Sales"
            else:
                team = "Inside Sales"

            priority = "P2"

            reason = (
                "Customer has an active sales opportunity"
            )

        elif not lost_opportunities.empty or status == "lost":

            stage = "Lost"
            team = "Win-back"
            priority = "P2"

            reason = (
                "Lead or opportunity is marked as lost"
            )

        elif status == "disqualified" or dormant:

            stage = "Dormant"
            team = "Reactivation"
            priority = "P3"

            reason = (
                "Lead is disqualified or inactive for more than 90 days"
            )

        elif status == "qualified" or score >= 60:

            stage = "SQL"

            if is_enterprise:
                team = "Enterprise Sales"
            else:
                team = "Inside Sales"

            priority = "P1" if score >= 80 else "P2"

            reason = (
                f"Sales-qualified lead with engagement score {score}"
            )

        elif score >= 30:

            stage = "MQL"
            team = "Marketing Nurture"
            priority = "P2"

            reason = (
                f"Marketing engagement score is {score}"
            )

        else:

            stage = "New Lead"
            team = "Marketing Nurture"
            priority = "P3"

            reason = (
                f"New lead with engagement score {score}"
            )

        # -----------------------------
        # 8. STORE ROUTING RESULT
        # -----------------------------

        results.append({

            "lead_id": lead_id,

            "lifecycle_stage": stage,

            "assigned_team": team,

            "priority": priority,

            "routing_reason": reason,

            "lead_score": score

        })

    result = pd.DataFrame(results)

    # Every clean lead must have exactly one routing record
    if result["lead_id"].duplicated().any():
        raise ValueError("Duplicate routing records found")

    if len(result) != len(leads):
        raise ValueError("Some leads were not classified")

    return result