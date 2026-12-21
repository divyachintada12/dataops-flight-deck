# Data Freshness Policy
## Dashboard freshness SLA
- The freshness SLA for critical dashboards is 60 minutes; for standard dashboards it is 120 minutes. A dashboard breaches its freshness SLA when the delay is at or above its applicable limit.
- The pipeline owner must maintain freshness monitors for every production dashboard and track the last successful refresh.
- A freshness alert should include the dataset name, dashboard tier, observed delay and expected refresh time.
## Recovery validation
- Before declaring freshness recovery, verify the latest dataset timestamp and confirm that the downstream dashboard has refreshed successfully.
- Record the recovery timestamp in the incident ticket.
