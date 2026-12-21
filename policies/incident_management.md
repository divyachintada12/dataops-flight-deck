# Incident Management Policy
## Incident severity classification
- An SLA breach affecting a critical dashboard is SEV-2; an SLA breach affecting only standard dashboards is SEV-3. Before a breach, assign WATCH at a delay of at least 30 minutes; otherwise assign NORMAL.
- Incident severity should be reassessed when new evidence changes the affected dashboard tier or observed delay.
## Escalation
- For SEV-2 escalation, notify the data engineering on-call engineer within 15 minutes and open an incident ticket.
- For SEV-3 escalation, notify the pipeline owner within 60 minutes and create a work item.
- For WATCH monitoring, review freshness alerts and monitor the pipeline until its next scheduled run.
- For NORMAL monitoring, continue routine monitoring with no incident ticket required.
## Closure
- Close an incident only after recovery validation, a recorded root cause or follow-up investigation, and communication to affected stakeholders.
