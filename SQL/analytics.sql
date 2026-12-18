-- 1. Number of leads in each lifecycle stage
SELECT
    lifecycle_stage,
    COUNT(DISTINCT lead_id) AS total_leads
FROM lead_lifecycle
GROUP BY lifecycle_stage
ORDER BY total_leads DESC;

/*
RESULT:

Lifecycle Stage       | Total Leads
-----------------------------------
New Lead              | 72
Active Customer       | 31
MQL                   | 29
SQL                   | 26
Opportunity           | 23
Lost                  | 16
Onboarding            | 15
Dormant               | 12
Renewal               | 9
At Risk               | 7
*/

-- 2. Workload per team and priority
SELECT
    assigned_team,
    priority,
    COUNT(DISTINCT lead_id) AS lead_count
FROM lead_lifecycle
GROUP BY assigned_team, priority
ORDER BY assigned_team, priority;
/*
RESULT:

Assigned Team         | Priority | Lead Count
---------------------------------------------
Account Management    | P2       | 31
Customer Success      | P1       | 15
Enterprise Sales      | P2       | 11
Inside Sales          | P2       | 38
Marketing Nurture     | P2       | 29
Marketing Nurture     | P3       | 72
Reactivation          | P3       | 12
Renewals              | P1       | 9
Service               | P1       | 7
Win-back              | P2       | 16


*/

-- 3. Customer lifetime value in the renewal window
SELECT
    l.lead_id,
    COALESCE(l.company_clean, 'Unknown') AS customer,
    COUNT(o.order_id) AS renewing_contracts,
    SUM(o.amount_clean) AS renewal_value,
    MIN(o.contract_end_date_clean) AS next_contract_end_date
FROM orders o
JOIN leads l
    ON o.lead_id = l.lead_id
WHERE
    date(o.contract_end_date_clean)
        BETWEEN date('2026-11-16')
        AND date('2026-11-16', '+90 days')
GROUP BY
    l.lead_id,
    l.company_clean
ORDER BY renewal_value DESC;
/*
RESULT:

Customer              | Renewal Value | Contract End Date
----------------------------------------------------------
North Logistics 22    | 120000        | 2026-12-25
Orbit Foods 7         | 60000         | 2027-01-04
Zen Health 58         | 60000         | 2027-01-03
Apex Foods 36         | 60000         | 2026-12-15
Summit Labs 79        | 60000         | 2026-11-28
Bright Mobility 56    | 12000         | 2026-11-23
Nova Retail 97        | 12000         | 2026-11-23
Pioneer Logistics 62  | 12000         | 2026-11-24
Apex Studio 70        | 12000         | 2026-12-26
Bright Logistics 28   | 5000          | 2026-11-22
North Finance 65      | 5000          | 2026-12-21
Bright Systems 74     | 5000          | 2026-11-27


*/

-- 4. Which lead source produces the best share of SQL-or-better leads?
SELECT
    COALESCE(l.source_clean, 'Unknown') AS lead_source,

    COUNT(DISTINCT l.lead_id) AS total_leads,

    COUNT(DISTINCT CASE
        WHEN ll.lifecycle_stage IN (
            'SQL',
            'Opportunity',
            'Onboarding',
            'Active Customer',
            'Renewal',
            'At Risk'
        )
        THEN l.lead_id
    END) AS sql_or_better_leads,

    ROUND(
        100.0 * COUNT(DISTINCT CASE
            WHEN ll.lifecycle_stage IN (
                'SQL',
                'Opportunity',
                'Onboarding',
                'Active Customer',
                'Renewal',
                'At Risk'
            )
            THEN l.lead_id
        END) / NULLIF(COUNT(DISTINCT l.lead_id), 0),
        2
    ) AS conversion_percentage
FROM leads l
JOIN lead_lifecycle ll
    ON l.lead_id = ll.lead_id

GROUP BY l.source_clean
ORDER BY conversion_percentage DESC;
/*
RESULT:

Lead Source    | Total Leads | SQL-or-Better | Conversion %
------------------------------------------------------------
Paid Search    | 34          | 19             | 55.88%
Trade Show     | 30          | 16             | 53.33%
Referral       | 34          | 17             | 50.00%
Website        | 40          | 19             | 47.50%
Webinar        | 34          | 15             | 44.12%
Outbound       | 32          | 12             | 37.50%
Partner        | 36          | 13             | 36.11%

*/

-- 5.High-severity open-ticket customers ranked by value
WITH customer_values AS (

    SELECT
        lead_id,
        SUM(amount_clean) AS total_customer_value
    FROM orders
    GROUP BY lead_id

),

high_severity_tickets AS (

    SELECT
        lead_id,
        COUNT(DISTINCT ticket_id) AS ticket_count
    FROM tickets
    WHERE LOWER(severity_clean) = 'high'
      AND LOWER(status_clean) = 'open'
    GROUP BY lead_id

)

SELECT
    l.lead_id,
    COALESCE(l.company_clean, 'Unknown') AS customer,
    h.ticket_count,
    COALESCE(c.total_customer_value, 0) AS customer_value

FROM high_severity_tickets h

JOIN leads l
    ON h.lead_id = l.lead_id

LEFT JOIN customer_values c
    ON h.lead_id = c.lead_id

ORDER BY customer_value DESC;
/*
RESULT:

Customer             | Ticket Count | Customer Value
-----------------------------------------------------
Pioneer Finance 91   | 1            | 120000
Summit Labs 79       | 1            | 60000
Pioneer Logistics 58 | 1            | 5000
North Finance 65     | 1            | 5000

*/