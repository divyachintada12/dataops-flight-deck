# Airflow Incident Runbook
## DAG investigation
- To investigate a delayed Airflow DAG, check the latest task logs, upstream dependency status and scheduler health before retrying a task.
- Identify whether a failure is caused by source lateness, exhausted retries, infrastructure errors or configuration drift.
- Never clear a production DAG run until the pipeline owner confirms that rerunning it is safe and idempotent.
## Retry safety
- For an Airflow retry, verify idempotency and obtain pipeline owner approval when the job writes to a production target.
- If the task is not idempotent, use the documented recovery or backfill procedure instead of a blind retry.
