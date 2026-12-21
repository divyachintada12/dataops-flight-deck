"""Shared text normalization; no answer-specific routes or FAQ matching."""
import re

STOP = set("""a an the this that those these i my me we our you your they their he she it its
what which who whom how when where why is are was were be been being do does did can could
shall should would will may might must of to for from on in at by as and or with if than
about regarding per please tell explain give find know need want allow allowed policy
policies company employee employees eligible many much long process procedure rules
rule requirement requirements amount
required get take use using set up""".split())
# General linguistic normalization and common enterprise vocabulary aliases.
ALIASES = {
    r"\bfrequency\b|\bcadence\b|\bevery\b": "cadence",
    r"\bdashboards\b": "dashboard",
    r"\bpipelines\b": "pipeline",
    r"\bbreach(?:es|ed)\b": "breach",
    r"\bdelayed\b": "delay",
    r"\bincidents\b": "incident",
    r"\bconsumers\b": "consumer",
    r"\bchanges\b": "change",
    r"\bclusters\b": "cluster",
    r"\bapprovals\b": "approval",
    r"\binvestigate|\binvestigation\b": "investigation",
    r"\bmaximum\b|\bmax\b|\blimits?\b|\ballowance\b|\bcaps?\b|\bthresholds?\b|\bup to\b": "limit",
    r"\bhow long\b|\blength\b": "duration",
    r"\bhow much\b": "limit",
    r"\bpaid time off\b": "pto",
    r"\bcarry(?:ing)?[ -]?over\b|\broll(?:ing)?[ -]?over\b": "carryover",
    r"\broll\b": "carryover",
    r"\bnext year\b": "next calendar year",
    r"\bnew hires?\b": "new employee",
    r"\bnew employees?\b": "new employee",
    r"\bmaternity leave\b|\bpaternity leave\b": "parental leave",
    r"\bwork from home\b|\bwfh\b": "remote",
    r"\bhome[ -]office\b": "homeoffice",
    r"\bmulti[ -]?factor authentication\b|\b2fa\b": "mfa",
    r"\bvirtual private network\b": "vpn",
    r"\bconfigure|\bconfiguring|\bconfiguration|\bsetup\b|\binstall(?:ation|ing)?\b": "configure",
    r"\bforgotten\b|\bforgot\b": "forgot",
    r"\bmobile device management\b": "mdm",
    r"\bdeadline\b|\btimeframe\b": "deadline",
    r"\bbusiness travel\b": "businesstravel",
    r"\bsick days?\b": "sick day",
    r"\breimbursements?\b|\breimbursed\b|\breimbursable\b": "reimburse",
    r"\breporting\b|\breported\b": "report",
    r"\bstolen\b|\btheft\b": "stolen",
    r"\binternationally\b|\babroad\b|\binternational\b": "international",
    r"\bcomplet(?:ed|ion|ing|e)\b": "complete",
    r"\bmandatory\b": "mandatory",
    r"\btraining\b": "training",
    r"\bsubmit(?:ted|ting)?\b|\bsubmission\b|\bfile\b": "submit",
    r"\bexpense claims?\b": "expense claim",
    r"\bsecurity patches\b": "security patch",
    r"\bpasswords\b": "password",
    r"\bcharacters\b": "character",
    r"\bdevices\b": "device",
    r"\bhours\b": "hour",
    r"\bdays\b": "day",
    r"\bweeks\b": "week",
    r"\bmonths\b": "month",
    r"\byears\b": "year",
    r"\bmeals\b": "meal",
    r"\breceipts\b": "receipt",
    r"\bexpenses\b": "expense",
    r"\bclaims\b": "claim",
}
def tokenize(text: str) -> list[str]:
    value = text.lower().replace("’", "'")
    for pattern, replacement in ALIASES.items():
        value = re.sub(pattern, replacement, value)
    return [x for x in re.findall(r"[a-z0-9]+", value) if x not in STOP]

def clauses(question: str) -> list[str]:
    # Deliberately conservative baseline: independent conjunctions / semicolons.
    return [x.strip(" ?.;,") for x in re.split(r"\s+and\s+|;|\?(?=\s*\S)", question, flags=re.I)
            if x.strip(" ?.;,")]

def question_terms(question: str) -> set[str]:
    # Intent markers are checked against actual evidence, not just text overlap.
    return set(tokenize(question)) - {"limit", "deadline", "duration"}

def matches_requested_value(question: str, quote: str) -> bool:
    """Conservative answer-shape checks; not a semantic entailment verifier."""
    tokens = set(tokenize(question))
    if "limit" in tokens:
        if tokens & {"expense", "reimburse", "meal", "homeoffice", "lodging"}:
            if not re.search(r"\$\s*\d", quote):
                return False
        elif not re.search(r"\b\d+\s+(?:[a-z-]+\s+){0,3}(?:day|week|month|year|hour|minute|character|password|%)", quote, re.I):
            return False
    if "deadline" in tokens or re.search(r"\bwhen\b", question, re.I):
        if not re.search(r"\b(?:within|before|after|by|at least|on|until|no later than)\b.{0,80}\b(?:\d+|first|next|start|returning|discovery)\b", quote, re.I):
            return False
    if "duration" in tokens:
        if not re.search(r"\b\d+\s+(?:fully paid\s+|paid\s+)?(?:day|week|month|year|hour|minute)", quote, re.I):
            return False
    return True
