"""Generate the fictional Flight Deck policy corpus."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent

POLICIES = {
    "hr_pto.md": """# Paid Time Off (PTO)
## Entitlement
- Full-time employees receive 20 days of PTO per calendar year, accrued monthly.
- Part-time employees earn prorated PTO based on their contracted hours.
## Carryover
- Employees may carry over up to 5 unused PTO days into the next calendar year; carried-over days expire on March 31.
- Unused PTO above the carryover limit is forfeited unless applicable law requires otherwise.
## Request procedure
- Submit planned PTO in the HR portal at least 10 business days before the requested start date.
- A manager must approve PTO before an employee books nonrefundable travel.
""",
    "hr_parental_leave.md": """# Parental Leave
## Paid leave duration
- Eligible birth and non-birth parents receive 12 weeks of fully paid parental leave following birth, adoption, or foster placement.
- Employees are eligible for parental leave after 6 months of continuous employment.
## Notice
- Notify HR and your manager at least 30 days before planned parental leave where practical.
- Unforeseen placements or emergencies should be reported to HR as soon as possible.
## Return to work
- HR coordinates a return-to-work discussion during the final two weeks of parental leave.
- Employees may request a temporary flexible schedule through their manager and HR.
""",
    "it_vpn.md": """# VPN and Remote Access
## VPN configuration
- To configure the VPN, install the approved SecureConnect client from the company software portal, enter vpn.example.test as the gateway, and sign in with your company account and MFA.
- Test VPN connectivity by opening the internal employee portal after sign-in.
- The client displays a connected status after the gateway authenticates the account and establishes an encrypted session with the corporate network.
- If an employee changes their primary laptop, IT must approve the replacement before the employee reconnects to internal services from the new device.
## Usage
- Employees must connect to the VPN before accessing internal systems from a public or home network.
- Do not share VPN credentials or use an unapproved VPN service for company work.
## Troubleshooting
- For VPN connection problems, restart the approved client and open a ticket with the IT Service Desk if the problem persists.
""",
    "it_devices.md": """# Device Compliance
## Registration
- All laptops used for company work must be enrolled in the company's mobile device management (MDM) system.
- IT registers company-issued laptops during onboarding; personal devices require explicit IT approval before enrollment.
## Security controls
- Compliant devices must have full-disk encryption, enabled endpoint protection, and automatic security updates.
- Devices must install critical security patches within 72 hours of release.
## Lost devices
- Report a lost or stolen company device to the IT Service Desk within 1 hour of discovery.
- IT may remotely lock or wipe a lost company device to protect corporate information.
""",
    "it_passwords.md": """# Password and Authentication Policy
## Password requirements
- Company passwords must contain at least 14 characters and must not reuse any of the previous 5 passwords.
- Employees must never share passwords or store them in unapproved plaintext files.
## Multi-factor authentication
- Multi-factor authentication (MFA) is mandatory for all company accounts, including email and HR systems.
- Use the approved authenticator app or a company-issued security key for MFA.
## Reset procedure
- Reset a forgotten company password through the self-service password portal and verify your identity with MFA.
- Contact the IT Service Desk if account recovery cannot be completed.
""",
    "expenses_general.md": """# Expense Reimbursement
## Submission deadline
- Submit expense reimbursement claims within 30 calendar days of the purchase date through the expense portal.
- Itemized receipts are required for every expense of $25 or more.
## Approval and payment
- The employee's manager must approve reimbursement claims before Finance processes them.
- Approved reimbursements are paid in the next regular payroll cycle.
- Finance reviews expense categories and supporting documentation and may return incomplete claims to the employee for correction before final approval.
- An employee who receives a returned claim should correct the requested information in the expense portal rather than submit a duplicate reimbursement request.
## Exclusions
- Personal purchases, traffic fines, and alcohol consumed outside an approved business event are not eligible for reimbursement.
""",
    "remote_work.md": """# Remote Work Guidelines
## Working hours
- Remote employees must be available during core collaboration hours from 10 AM to 3 PM in their team's agreed time zone.
- Employees and managers agree on the remaining working hours.
## Work locations
- Employees must obtain written manager and HR approval before working internationally.
- Remote employees must work from a private, secure location and protect confidential information.
## Meetings
- Keep the company calendar updated with availability and attend required team meetings.
""",
    "onboarding.md": """# Employee Onboarding Manual
## First day checklist
- New employees must complete identity verification, set up their company email, and collect their approved laptop on the first workday.
- The hiring manager introduces the new employee to their team and assigns an onboarding buddy.
- The onboarding buddy provides guidance on team communication practices, meeting etiquette, and shared resources during the employee's first month.
- Employees should review the company's internal directory and bookmark the HR and IT Service Desk portals during the first week.
## Mandatory training
- New employees must complete security awareness and code of conduct training within 10 business days of their start date.
- HR tracks training completion in the learning portal.
## IT support
- New employees can request software and account access through the IT Service Desk portal.
- IT provides access only after the relevant system owner approves the request.
""",
    "data_freshness.md": """# Data Freshness Policy
## Dashboard freshness SLA
- The freshness SLA for critical dashboards is 60 minutes; for standard dashboards it is 120 minutes. A dashboard breaches its freshness SLA when the delay is at or above its applicable limit.
- The pipeline owner must maintain freshness monitors for every production dashboard and track the last successful refresh.
- A freshness alert should include the dataset name, dashboard tier, observed delay and expected refresh time.
## Recovery validation
- Before declaring freshness recovery, verify the latest dataset timestamp and confirm that the downstream dashboard has refreshed successfully.
- Record the recovery timestamp in the incident ticket.
""",
    "incident_management.md": """# Incident Management Policy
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
""",
    "airflow_runbook.md": """# Airflow Incident Runbook
## DAG investigation
- To investigate a delayed Airflow DAG, check the latest task logs, upstream dependency status and scheduler health before retrying a task.
- Identify whether a failure is caused by source lateness, exhausted retries, infrastructure errors or configuration drift.
- Never clear a production DAG run until the pipeline owner confirms that rerunning it is safe and idempotent.
## Retry safety
- For an Airflow retry, verify idempotency and obtain pipeline owner approval when the job writes to a production target.
- If the task is not idempotent, use the documented recovery or backfill procedure instead of a blind retry.
""",
    "stakeholder_comms.md": """# Stakeholder Communication Playbook
## Incident updates
- For a SEV-2 stakeholder update, notify affected dashboard owners with the observed delay, affected dataset, incident severity and next update time. Do not promise an estimated recovery time without evidence.
- Send a SEV-2 stakeholder update every 30 minutes until recovery is confirmed.
- For a SEV-3 stakeholder update, notify affected dashboard owners with the observed delay, affected dataset and planned next action.
- Send a SEV-3 stakeholder update every 60 minutes until recovery is confirmed.
## Resolution notification
- Once recovery is validated, send a resolution notification containing the recovery time and known impact.
""",
    "cloud_costs.md": """# Cloud Cost Management
## Databricks daily cost anomaly
- A Databricks daily cost increase of 30% or more against the previous seven-day average triggers a cost anomaly investigation.
- For a cost anomaly investigation, review the compute usage by workload, identify long-running jobs and clusters, and notify the platform cost owner.
- Confirm that a suspected cost anomaly is not caused by a planned backfill before recommending mitigation.
## Cost approvals
- A new production cluster with an estimated monthly cost above $1,000 requires approval from both the platform owner and Finance.
""",
    "data_access.md": """# Production Data Access Policy
## Access approval
- Production database access requires a ticket with business justification, approval from the data owner and a least-privilege role.
- Temporary production access expires after 7 days unless the data owner explicitly renews the request.
## Sensitive data
- Never copy production personal data into an unrestricted development environment.
- Access to restricted datasets requires explicit authorization and audit logging.
""",
    "schema_change.md": """# Data Schema Change Policy
## Breaking changes
- A breaking schema change requires 14 calendar days of advance notice to all registered downstream consumers and approval from the data product owner.
- A backward-compatible schema change may be deployed after automated contract tests pass.
## Deployment and rollback
- Production schema deployments require a tested rollback plan and a documented owner.
- After deployment, validate downstream contracts and monitor critical data quality checks.
""",
}

def generate(target=ROOT/"policies", overwrite=False):
    target.mkdir(parents=True,exist_ok=True)
    for name,content in POLICIES.items():
        path=target/name
        if path.exists() and path.read_text(encoding="utf-8")!=content and not overwrite:
            raise RuntimeError(f"{path} differs; use --overwrite only to restore fictional corpus")
        path.write_text(content,encoding="utf-8")
    return len(POLICIES)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--overwrite",action="store_true")
    a=p.parse_args()
    print(f"Generated {generate(overwrite=a.overwrite)} fictional enterprise policies")
