import json
import re
from datetime import date
from dateutil import parser
import pandas as pd

TODAY = date(2026, 11, 16)

# Standard country names
COUNTRY_MAP = {
    "us": "USA",
    "usa": "USA",
    "united states": "USA",
    "in": "India",
    "india": "India",
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "germany": "Germany",
    "uae": "UAE",
    "united arab emirates": "UAE"
}

# Allowed values
VALID_LEAD_STATUSES = {
    "new", "working", "qualified",
    "converted", "lost", "disqualified"
}

VALID_OPP_STAGES = {
    "qualification", "proposal",
    "negotiation", "closed won", "closed lost"
}

VALID_TICKET_STATUSES = {
    "open", "pending", "escalated", "closed"
}

VALID_SEVERITIES = {
    "low", "medium", "high"
}


# Lead scoring weights
ACTIVITY_WEIGHTS = {
    "web_visit": 2,
    "email_open": 2,
    "form_submit": 8,
    "call": 10,
    "meeting": 15,
    "demo_request": 20
}


# -----------------------------------
# 1. REJECTED RECORDS
# -----------------------------------

class Rejects:

    def __init__(self):
        self.rows = []

    def add(self, entity, record_id, reason, raw):

        self.rows.append({
            "entity": entity,
            "record_id": record_id,
            "reason": reason,
            "raw_record": json.dumps(
                raw,
                ensure_ascii=False,
                default=str
            )
        })

    def frame(self):

        return pd.DataFrame(
            self.rows,
            columns=[
                "entity",
                "record_id",
                "reason",
                "raw_record"
            ]
        )


# -----------------------------------
# 2. BASIC CLEANING FUNCTIONS
# -----------------------------------

def clean_text(value):

    if value is None:
        return ""

    return str(value).strip()


def clean_email(value):

    email = clean_text(value).lower()

    if not email:
        return ""

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
    )

    if re.fullmatch(pattern, email):
        return email

    return ""


def clean_phone(value):

    raw = clean_text(value)

    if not raw:
        return ""

    digits = re.sub(r"\D", "", raw)

    if 7 <= len(digits) <= 15:
        return "+" + digits

    return ""


def parse_date(value):

    value = clean_text(value)

    if not value:
        return pd.NaT

    try:

        if re.fullmatch(
            r"\d{4}-\d{1,2}-\d{1,2}",
            value
        ):
            parsed = parser.parse(
                value,
                yearfirst=True
            )
        else:
            parsed = parser.parse(
                value,
                dayfirst=True
            )

        return pd.Timestamp(parsed.date())

    except (ValueError, TypeError, OverflowError):

        return pd.NaT


def parse_amount(value):

    value = clean_text(value)

    if not value:
        return None

    value = (
        value.replace(",", "")
        .replace("$", "")
        .replace("£", "")
        .replace("€", "")
        .strip()
    )

    value = re.sub(r"[^0-9.\-]", "", value)

    try:

        number = float(value)

        if number >= 0:
            return number

        return None

    except ValueError:

        return None


def normalize_country(value):

    country = clean_text(value).lower()

    return COUNTRY_MAP.get(country, "")


def normalize_status(value, allowed):

    status = clean_text(value).lower()

    status = re.sub(r"\s+", " ", status)

    if status in allowed:
        return status

    return ""


# -----------------------------------
# 3. CLEAN CHILD RECORDS
# -----------------------------------

def clean_child(
    df,
    entity,
    id_col,
    date_cols,
    rejects,
    lead_map,
    valid_lead_ids
):

    out = df.copy()

    # Find duplicate or missing child IDs
    duplicated = (
        out[id_col].duplicated(keep="first")
        | out[id_col].eq("")
    )

    for idx in out.index[duplicated]:

        rejects.add(
            entity,
            out.at[idx, id_col],
            "duplicate_or_missing_record_id",
            df.loc[idx].to_dict()
        )

    out = out.loc[~duplicated].copy()

    keep = []

    for idx, row in out.iterrows():

        old_id = clean_text(row.get("lead_id", ""))

        # Check lead relationship
        if not old_id or old_id not in lead_map:

            rejects.add(
                entity,
                row[id_col],
                "orphan_or_missing_lead_reference",
                row.to_dict()
            )

            continue

        canonical_id = lead_map[old_id]

        if canonical_id not in valid_lead_ids:

            rejects.add(
                entity,
                row[id_col],
                "linked_lead_rejected",
                row.to_dict()
            )

            continue

        # Attach child record to canonical lead
        out.at[idx, "lead_id"] = canonical_id

        bad = False

        for col in date_cols:

            parsed = parse_date(row.get(col, ""))

            if pd.isna(parsed):

                rejects.add(
                    entity,
                    row[id_col],
                    f"invalid_{col}",
                    row.to_dict()
                )

                bad = True
                break

            out.at[idx, col + "_clean"] = (
                parsed.date().isoformat()
            )

        if not bad:
            keep.append(idx)

    return out.loc[keep].copy()


# -----------------------------------
# 4. MAIN TRANSFORMATION FUNCTION
# -----------------------------------

def transform_all(raw, today=TODAY):

    rejects = Rejects()

    counts = {
        f"{name}_extracted": len(df)
        for name, df in raw.items()
    }

    # =================================
    # LEADS CLEANING
    # =================================

    leads = raw["leads"].copy()

    leads["email_clean"] = (
        leads.email.map(clean_email)
    )

    leads["created_date_clean"] = (
        leads.created_date.map(parse_date)
    )

    leads["country_clean"] = (
        leads.country.map(normalize_country)
    )

    leads["lead_status_clean"] = (
        leads.lead_status.map(
            lambda x: normalize_status(
                x,
                VALID_LEAD_STATUSES
            )
        )
    )

    leads["phone_clean"] = (
        leads.phone.map(clean_phone)
    )

    leads["company_size_clean"] = pd.to_numeric(
        leads.company_size,
        errors="coerce"
    )

    leads["company_clean"] = (
        leads.company.map(clean_text)
    )

    leads["source_clean"] = (
        leads.source.map(
            lambda x: clean_text(x).title()
        )
    )

    leads["first_name_clean"] = (
        leads.first_name.map(
            lambda x: clean_text(x).title()
        )
    )

    leads["last_name_clean"] = (
        leads.last_name.map(
            lambda x: clean_text(x).title()
        )
    )

    leads["industry_clean"] = (
        leads.industry.map(clean_text)
    )

    leads["owner_clean"] = (
        leads.owner.map(clean_text)
    )

    # =================================
    # LEAD VALIDATION
    # =================================

    lead_map = {}

    valid_candidates = []

    for idx, row in leads.iterrows():

        lead_id = clean_text(row.lead_id)

        if not lead_id:

            rejects.add(
                "leads",
                lead_id,
                "missing_lead_id",
                row.to_dict()
            )

            continue

        if not row.email_clean:

            rejects.add(
                "leads",
                lead_id,
                "missing_or_invalid_email",
                row.to_dict()
            )

            continue

        if pd.isna(row.created_date_clean):

            rejects.add(
                "leads",
                lead_id,
                "invalid_created_date",
                row.to_dict()
            )

            continue

        if not row.lead_status_clean:

            rejects.add(
                "leads",
                lead_id,
                "invalid_lead_status",
                row.to_dict()
            )

            continue

        valid_candidates.append(idx)

    # =================================
    # LEAD DEDUPLICATION
    # =================================

    candidates = leads.loc[
        valid_candidates
    ].copy()

    candidates = candidates.sort_values(
        ["created_date_clean", "lead_id"]
    )

    canonical_by_email = {}

    valid_lead_ids = set()

    for idx, row in candidates.iterrows():

        email = row.email_clean

        if email in canonical_by_email:

            lead_map[row.lead_id] = (
                canonical_by_email[email]
            )

            rejects.add(
                "leads",
                row.lead_id,
                f"duplicate_email_of_{canonical_by_email[email]}",
                row.to_dict()
            )

        else:

            canonical_by_email[email] = row.lead_id

            lead_map[row.lead_id] = row.lead_id

            valid_lead_ids.add(row.lead_id)

    # Preserve mapping for rejected lead IDs too
    for _, row in leads.iterrows():

        lead_map.setdefault(
            row.lead_id,
            row.lead_id
        )

    clean_leads = leads[
        leads.lead_id.isin(valid_lead_ids)
    ].copy()

    clean_leads = clean_leads.drop_duplicates(
        "lead_id"
    )

    clean_leads["created_date_clean"] = (
        clean_leads.created_date_clean.map(
            lambda x: x.date().isoformat()
        )
    )

    counts["leads_after_validation_and_dedup"] = (
        len(clean_leads)
    )

    # =================================
    # ACTIVITIES CLEANING
    # =================================

    activities = clean_child(
        raw["activities"],
        "activities",
        "activity_id",
        ["activity_date"],
        rejects,
        lead_map,
        valid_lead_ids
    )

    activities["activity_type_clean"] = (
        activities.activity_type.map(
            lambda x: clean_text(x).lower()
        )
    )

    valid_types = set(ACTIVITY_WEIGHTS)

    bad_type = ~activities.activity_type_clean.isin(
        valid_types
    )

    for idx in activities.index[bad_type]:

        rejects.add(
            "activities",
            activities.at[idx, "activity_id"],
            "invalid_activity_type",
            activities.loc[idx].to_dict()
        )

    activities = activities.loc[~bad_type].copy()

    activities["activity_dt"] = pd.to_datetime(
        activities.activity_date_clean,
        errors="coerce"
    )

    future = activities.activity_dt.dt.date > today

    for idx in activities.index[future]:

        rejects.add(
            "activities",
            activities.at[idx, "activity_id"],
            "future_activity_date",
            activities.loc[idx].to_dict()
        )

    activities = activities.loc[~future].copy()

    # =================================
    # OPPORTUNITIES CLEANING
    # =================================

    opportunities = clean_child(
        raw["opportunities"],
        "opportunities",
        "opp_id",
        ["close_date"],
        rejects,
        lead_map,
        valid_lead_ids
    )

    opportunities["stage_clean"] = (
        opportunities.stage.map(
            lambda x: clean_text(x).lower()
        )
    )

    bad_stage = ~opportunities.stage_clean.isin(
        VALID_OPP_STAGES
    )

    for idx in opportunities.index[bad_stage]:

        rejects.add(
            "opportunities",
            opportunities.at[idx, "opp_id"],
            "invalid_stage",
            opportunities.loc[idx].to_dict()
        )

    opportunities = opportunities.loc[
        ~bad_stage
    ].copy()

    opportunities["amount_clean"] = (
        opportunities.amount.map(parse_amount)
    )

    bad_amount = opportunities.amount_clean.isna()

    for idx in opportunities.index[bad_amount]:

        rejects.add(
            "opportunities",
            opportunities.at[idx, "opp_id"],
            "invalid_amount",
            opportunities.loc[idx].to_dict()
        )

    opportunities = opportunities.loc[
        ~bad_amount
    ].copy()

    # =================================
    # ORDERS CLEANING
    # =================================

    orders = clean_child(
        raw["orders"],
        "orders",
        "order_id",
        ["order_date", "contract_end_date"],
        rejects,
        lead_map,
        valid_lead_ids
    )

    orders["amount_clean"] = (
        orders.amount.map(parse_amount)
    )

    bad_amount = orders.amount_clean.isna()

    for idx in orders.index[bad_amount]:

        rejects.add(
            "orders",
            orders.at[idx, "order_id"],
            "invalid_amount",
            orders.loc[idx].to_dict()
        )

    orders = orders.loc[~bad_amount].copy()

    # =================================
    # TICKETS CLEANING
    # =================================

    tickets = clean_child(
        raw["tickets"],
        "tickets",
        "ticket_id",
        ["opened_date"],
        rejects,
        lead_map,
        valid_lead_ids
    )

    tickets["status_clean"] = (
        tickets.status.map(
            lambda x: normalize_status(
                x,
                VALID_TICKET_STATUSES
            )
        )
    )

    tickets["severity_clean"] = (
        tickets.severity.map(
            lambda x: normalize_status(
                x,
                VALID_SEVERITIES
            )
        )
    )

    bad = (
        tickets.status_clean.eq("")
        | tickets.severity_clean.eq("")
    )

    for idx in tickets.index[bad]:

        rejects.add(
            "tickets",
            tickets.at[idx, "ticket_id"],
            "invalid_status_or_severity",
            tickets.loc[idx].to_dict()
        )

    tickets = tickets.loc[~bad].copy()

    # =================================
    # FINAL COUNTS
    # =================================

    counts.update({
        "activities_clean": len(activities),
        "opportunities_clean": len(opportunities),
        "orders_clean": len(orders),
        "tickets_clean": len(tickets)
    })

    counts["rejects_total"] = len(rejects.rows)

    return {
        "leads": clean_leads,
        "activities": activities,
        "opportunities": opportunities,
        "orders": orders,
        "tickets": tickets,
        "rejects": rejects.frame(),
        "counts": counts
    }
