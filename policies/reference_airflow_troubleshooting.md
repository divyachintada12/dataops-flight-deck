# Apache Airflow troubleshooting reference
## Queued tasks
- To troubleshoot an Airflow task stuck in the queued state, inspect scheduler logs, confirm workers can accept tasks, and investigate executor dispatch and available worker capacity.
- Airflow can fail or retry a task that exceeds the scheduler.task_queued_timeout setting.
## Running tasks
- An Airflow task instance heartbeat timeout occurs when heartbeats stop. The scheduler can fail or reschedule that instance.
- Investigate Airflow heartbeat timeouts using task logs, worker availability, and infrastructure events such as memory exhaustion or worker restarts.
