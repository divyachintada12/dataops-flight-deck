"""Policy-driven incident simulation. Does not read or modify live systems."""
from dataclasses import asdict, dataclass, field
import re
from rag_pipeline import PolicyRAG, REFUSAL, Evidence

@dataclass
class Incident:
    dataset: str
    delay_minutes: int
    tier: str
    refused: bool=True
    reason: str=""
    severity: str="UNKNOWN"
    sla_minutes: int|None=None
    sla_breached: bool|None=None
    actions: list[Evidence]=field(default_factory=list)
    citations: list[Evidence]=field(default_factory=list)
    draft: str=""
    trace: list[dict]=field(default_factory=list)

    def to_dict(self):
        return asdict(self)

def simulate(rag: PolicyRAG, dataset: str, delay_minutes: int, tier: str) -> Incident:
    """Retrieve rule statements, parse explicit values, then apply deterministic rules.

    The parser is deliberately limited to the synthetic rule formats. Missing,
    ambiguous, or changed-format evidence causes refusal rather than a guessed rule.
    Dataset, delay and criticality come from the simulation, not from a backend.
    """
    dataset=dataset.strip()
    outcome=Incident(dataset,delay_minutes,tier)
    def decline(reason):
        outcome.reason=reason
        outcome.severity="UNKNOWN"
        outcome.sla_minutes=None
        outcome.sla_breached=None
        outcome.actions=[]
        outcome.citations=[]
        outcome.draft=""
        return outcome
    if not dataset or len(dataset)>80 or not isinstance(delay_minutes,int) or delay_minutes<0 or tier not in {"critical","standard"}:
        return decline("invalid_simulation_input")
    def get(query, source):
        result=rag.answer(query)
        outcome.trace.append(result.to_dict())
        if result.refused or len(result.evidence)!=1 or result.evidence[0].source!=source:
            raise ValueError(f"Missing evidence for {query}")
        return result.evidence[0]
    try:
        sla=get("What is the dashboard freshness SLA?","data_freshness.md")
        severity=get("What is the SLA breach severity?","incident_management.md")
        sm=re.fullmatch(r"The freshness SLA for critical dashboards is (\d+) minutes; for standard dashboards it is (\d+) minutes\. A dashboard breaches its freshness SLA when the delay is at or above its applicable limit\.",sla.quote)
        rm=re.fullmatch(r"An SLA breach affecting a critical dashboard is (SEV-\d+); an SLA breach affecting only standard dashboards is (SEV-\d+)\. Before a breach, assign (WATCH) at a delay of at least (\d+) minutes; otherwise assign (NORMAL)\.",severity.quote)
        if not sm or not rm:
            return decline("unsupported_rule_format")
        critical_sla,standard_sla=map(int,sm.groups())
        critical_sev,standard_sev,watch,watch_at,normal=rm.groups()
        watch_at=int(watch_at)
        if not 0<=watch_at<min(critical_sla,standard_sla) or critical_sla>standard_sla:
            return decline("inconsistent_policy_thresholds")
        threshold=critical_sla if tier=="critical" else standard_sla
        breached=delay_minutes>=threshold
        classification=(critical_sev if tier=="critical" else standard_sev) if breached else watch if delay_minutes>=watch_at else normal
        action_query=f"What is the {classification} escalation?" if breached else f"What is the {classification} incident monitoring?"
        escalation=get(action_query,"incident_management.md")
        details=[escalation]
        sources=[sla,severity,escalation]
        draft=""
        if breached:
            investigation=get("How do I investigate a delayed Airflow DAG?","airflow_runbook.md")
            communication=get(f"What is the {classification} stakeholder update?","stakeholder_comms.md")
            frequency=get(f"What is the {classification} stakeholder update frequency?","stakeholder_comms.md")
            interval=re.search(r"every (\d+) minutes",frequency.quote)
            if not interval:
                return decline("unsupported_communication_interval")
            details.extend([investigation,communication,frequency])
            sources.extend([investigation,communication,frequency])
            draft=(f"[SIMULATION] {classification} — {dataset} is delayed by {delay_minutes} minutes "
                   f"(freshness SLA: {threshold} minutes; {tier} dashboard). "
                   f"Investigation and escalation are recommended; recovery time is not yet known. "
                   f"Next update within {interval.group(1)} minutes from this simulated notice.")
        outcome.refused=False
        outcome.reason="classified_from_retrieved_policy_rules"
        outcome.severity=classification
        outcome.sla_minutes=threshold
        outcome.sla_breached=breached
        outcome.actions=details
        outcome.citations=sources
        outcome.draft=draft
        return outcome
    except (ValueError,TypeError):
        return decline("required_policy_evidence_unavailable")

if __name__=="__main__":
    import argparse
    import json
    from pathlib import Path
    from ingest import DEFAULT_INDEX
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",default="marketing_daily")
    p.add_argument("--delay",type=int,default=120)
    p.add_argument("--tier",choices=["critical","standard"],default="critical")
    p.add_argument("--index-dir",type=Path,default=DEFAULT_INDEX)
    a=p.parse_args()
    print(json.dumps(simulate(PolicyRAG(a.index_dir),a.dataset,a.delay,a.tier).to_dict(),indent=2))
