# Design Decisions and Trade-offs

## 1. Business Assumptions

The following assumptions were made while designing the CRM lifecycle pipeline:

1. A contract ending within 90 days is considered due for renewal.
2. An order placed within the last 30 days indicates that the customer is in onboarding.
3. Companies with at least 500 employees are assigned to Enterprise Sales.
4. Activity scores of 30 and 60 are used as MQL and SQL thresholds respectively.
5. Leads with no activity for more than 90 days are considered dormant.
6. Normalized email addresses are used as the primary key for lead deduplication.

These assumptions should be validated with business stakeholders.

## 2. Technical Decisions

- **Python and Pandas:** Used for extraction, data cleaning and transformation.
- **SQLite:** Selected as a lightweight relational warehouse.
- **Full-refresh loading:** Used to make repeated executions consistent and idempotent.
- **Activity-based scoring:** Higher-intent activities receive higher scores.
- **Priority-based routing:** Ensures each clean lead receives exactly one lifecycle stage and one owning team.
- **Email-based deduplication:** Used to identify duplicate contact records and preserve child-record relationships through canonical lead IDs.

## 3. Trade-offs

- Full refresh is simple but may be inefficient for larger datasets.
- Email-based deduplication cannot reliably identify duplicate people with missing or shared email addresses.
- Fixed scoring thresholds may need recalibration using historical conversion data.
- Routing rules are currently implemented in Python rather than a configurable rule engine.

## 4. Future Improvements

- Implement incremental loading.
- Maintain historical lifecycle snapshots.
- Store business rules and thresholds in configuration tables.
- Introduce rule versioning and audit history.
- Add automated data-quality alerts.
- Expand tests for date parsing, amount validation, deduplication and routing precedence.