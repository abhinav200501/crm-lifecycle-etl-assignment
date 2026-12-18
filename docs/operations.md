# Part D: Quality and Operations

## 1. Automated Testing

Automated tests are used to verify that the ETL pipeline produces reliable and consistent results.

The testing strategy covers three important areas:

### A. Data Cleaning Tests

These tests validate that:
- Email addresses are normalized to lowercase and invalid email addresses are rejected.
- Phone numbers are cleaned into a consistent format.
- Dates and monetary amounts are converted into valid standardized values.
- Invalid records are moved to the rejects table with a meaningful rejection reason.
- Child records retain valid references to their corresponding leads.

### B. Routing Tests

These tests verify that:
- Every clean lead receives exactly one lifecycle stage and one assigned team.
- A customer with a high-severity unresolved support ticket is assigned to the At Risk stage and Service team.
- Renewal and onboarding conditions take precedence over ordinary sales qualification.
- The assigned priority and routing reason are populated.

### C. Idempotency Test

The pipeline is executed twice using the same input data. The resulting lifecycle record counts are compared to ensure that repeated executions do not create duplicate records.

The current idempotency test passes successfully.

## 2. Nightly Production Execution

In production, I would schedule the ETL pipeline to run once every night after the CRM exports are available.

The proposed workflow is:

1. **Extract:** Retrieve the five latest CRM CSV extracts.
2. **Validate:** Check file availability, schema, data types and basic completeness.
3. **Transform:** Normalize fields, remove duplicate leads, validate child relationships and quarantine invalid records.
4. **Score and classify:** Calculate activity-based lead scores and assign lifecycle stages, teams and priorities.
5. **Load:** Store the cleaned records in the relational warehouse and generate team-specific work queues.
6. **Reconcile:** Compare extracted, accepted, rejected and loaded row counts.
7. **Report:** Record the run status and notify the responsible team if the pipeline fails or data-quality thresholds are exceeded.

A scheduler such as Apache Airflow, a cloud-native scheduler or a Windows/Linux scheduled task could trigger the pipeline. For a larger production environment, I would prefer an orchestration tool such as Airflow because it supports retries, dependencies, monitoring and execution history.

## 3. Detecting a Bad Run

I would monitor the following conditions:

- One or more source files are missing or empty.
- The input schema changes unexpectedly.
- The number of rejected records increases significantly compared with previous runs.
- Duplicate lead IDs appear in the lifecycle output.
- Child records reference leads that do not exist.
- The number of routed leads does not match the number of valid leads.
- Required fields such as lifecycle stage, assigned team or priority are missing.
- Database loading or work-queue generation fails.

If a critical validation fails, the pipeline should mark the run as failed, retain the previous successful warehouse snapshot and alert the data engineering team.

Each run should record its execution ID, timestamp, source row counts, accepted row counts, rejected row counts, output row counts and final status.

## 4. Handling Business Rule Changes Without Rewriting History

Business rules may change over time. For example, the business may decide that the SQL lead-score threshold should increase from 60 to 70.

Instead of overwriting the existing rule, I would maintain versioned business rules.

For example:

| Rule Version | SQL Threshold | Effective From |
|---|---:|---|
| v1 | 60 | 2026-11-16 |
| v2 | 70 | 2026-12-01 |

Every pipeline run should store the rule version used to classify leads.

I would also maintain daily lifecycle snapshots or historical classification records containing:

- Lead ID
- Lifecycle stage
- Assigned team
- Priority
- Lead score
- Rule version
- Snapshot date

When the SQL threshold changes, future pipeline runs use version 2. Existing historical snapshots remain unchanged and continue to show the classification made under version 1.

If historical data needs to be recalculated for analysis, I would create a separate restated dataset rather than silently overwriting the original results.

This provides traceability, reproducibility and a clear audit history.

## Conclusion

The production approach focuses on data quality, reliable execution, monitoring and traceability. Automated tests protect the cleaning and routing logic, while versioned business rules and historical snapshots ensure that changes can be introduced without losing the history of previous decisions.