
# Part A: CRM Lifecycle Design

## 1. Lifecycle Stages and Entry Conditions

The lifecycle model uses information from the five CRM extracts: leads, activities, opportunities, orders and tickets. Each valid lead is assigned exactly one lifecycle stage based on its current customer and sales activity.

| Lifecycle Stage | Entry Condition | Owning Team |
|---|---|---|
| **At Risk** | Lead/customer has a high-severity ticket that is Open, Pending or Escalated. | Service |
| **Renewal** | Customer has a contract ending within the next 90 days. | Renewals |
| **Onboarding** | Customer has placed an order within the last 30 days. | Customer Success |
| **Active Customer** | Customer has at least one historical order but is not currently in the renewal or onboarding window. | Account Management |
| **Opportunity** | Lead has an active opportunity in Qualification, Proposal or Negotiation. | Inside Sales / Enterprise Sales |
| **Lost** | Lead has a Closed Lost opportunity or a lost lead status, provided no higher-priority condition applies. | Win-back |
| **Dormant** | Lead has had no activity for more than 90 days, or has a disqualified status, provided no higher-priority condition applies. | Reactivation |
| **SQL (Sales Qualified Lead)** | Lead has a qualified status or an activity-based score of at least 60. | Inside Sales / Enterprise Sales |
| **MQL (Marketing Qualified Lead)** | Lead has an activity-based score of at least 30 but does not meet SQL conditions. | Marketing Nurture |
| **New Lead** | Lead does not meet any of the above conditions. | Marketing Nurture |

The model uses activity data to calculate a lead score. Higher-intent activities such as meetings, calls and demo requests receive more weight than website visits and email opens.

## 2. Team Ownership and Routing Priority

Each lifecycle stage is assigned to the team best positioned to take the next action.

- **Service:** Handles customers with serious unresolved support issues.
- **Renewals:** Focuses on customers whose contracts are approaching expiration.
- **Customer Success:** Manages recently acquired customers during onboarding.
- **Account Management:** Maintains relationships with existing active customers.
- **Inside Sales:** Handles qualified opportunities and leads below the enterprise-size threshold.
- **Enterprise Sales:** Handles larger business opportunities.
- **Win-back:** Re-engages leads or customers with lost opportunities.
- **Reactivation:** Attempts to re-engage dormant or disqualified leads.
- **Marketing Nurture:** Engages new and marketing-qualified leads until they are ready for sales.

### Stage Precedence

A lead may satisfy multiple lifecycle conditions simultaneously. To prevent multiple assignments, a priority-based routing system is implemented.

The precedence is:

1. At Risk
2. Renewal
3. Onboarding
4. Active Customer
5. Opportunity
6. Lost
7. Dormant
8. SQL
9. MQL
10. New Lead

For example, if a customer has an active opportunity but also has a high-severity open support ticket, the lead is assigned to **At Risk** and routed to Service. Resolving the customer issue takes priority over pursuing additional sales.

Similarly, a customer approaching contract expiration is assigned to Renewals before being considered an ordinary Active Customer.

Every clean lead receives exactly one lifecycle stage, one owning team, one priority and a human-readable routing reason.

## 3. Business Rules and Assumptions

Since the extracts do not define every business policy, the following assumptions were made:

| Assumption | Reason | Question for the Business |
|---|---|---|
| A contract ending within 90 days is considered due for renewal. | Provides sufficient time for the renewals team to contact customers. | Should the renewal window be 30, 60 or 90 days? |
| An order placed within the last 30 days indicates a customer in onboarding. | Recently acquired customers are likely to need implementation and product support. | How long should the onboarding stage last? |
| Companies with at least 500 employees are routed to Enterprise Sales. | Larger organizations may require a more specialized sales process. | What company-size threshold defines an enterprise account? |
| An activity score of 60 or above qualifies a lead as SQL, while 30 or above qualifies it as MQL. | Separates high-intent leads from leads requiring further nurturing. | Should these thresholds be validated against historical conversion rates? |
| A lead is considered dormant after more than 90 days without activity. | Identifies leads that may need re-engagement. | Should dormancy be based on the last activity date or another engagement signal? |
| Normalized email is used as the primary deduplication key. | Email provides a practical way to identify duplicate contact records. | How should records without valid email addresses or with shared email addresses be deduplicated? |

