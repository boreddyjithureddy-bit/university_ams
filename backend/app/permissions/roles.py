"""Permission catalogue and the fifteen access levels.

A permission is "<module>.<action>". Each permission a role holds has a data scope:
  all        - every record
  faculty    - records of employees in any department of the holder's faculty
  department - records of employees in the holder's own department
  self       - only the holder's own records
"""

ACTIONS = ("create", "read", "update", "delete", "approve", "reject", "forward", "recommend",
           "verify", "download", "print", "export", "assign", "revoke", "archive")

MODULES = ("university", "organization", "persons", "employees", "professional", "recruitment",
           "appointments", "duties", "permissions", "attendance", "leave", "salary", "payroll",
           "increments", "promotions", "transfers", "performance", "training", "disciplinary",
           "grievances", "retirement", "pension", "documents", "reports", "notifications",
           "settings", "audit")

# Approval step capabilities used by workflows.
STEPS = ("approve.reporting", "approve.hod", "approve.dean", "approve.hr", "approve.finance",
         "approve.committee", "approve.authority")


def _grant(modules: str, actions: str) -> set[str]:
    return {f"{m}.{a}" for m in modules.split() for a in actions.split()}


ALL = {f"{m}.{a}" for m in MODULES for a in ACTIONS} | set(STEPS)
_EVERY = " ".join(MODULES)
_BASE = _grant("university organization notifications", "read")
_SELF = _BASE | _grant(
    "persons employees professional duties attendance leave salary payroll increments promotions "
    "transfers performance training grievances retirement pension documents", "read") | _grant(
    "payroll documents", "download print") | _grant("leave attendance grievances documents persons", "create") | _grant(
    "persons professional", "update create") | _grant("duties performance", "update")



def _role(scope: str, description: str, grants: set[str], own: set[str] | None = None):
    """grants apply at `scope`; `own` grants apply only to the holder's own records."""
    merged = {code: "self" for code in (own or set())}
    merged.update({code: scope for code in grants})
    return scope, description, merged


ROLES = {
    "System Super Administrator": _role("all", "Full technical and functional control", ALL),
    "University Administrator": _role("all", "University-wide administration", ALL - _grant("permissions audit settings", "create update delete assign revoke")),
    "Chancellor Office": _role("all", "Governance reports and statutory matters", _BASE | _grant("university reports", "read export download print") | _grant("employees performance retirement appointments", "read") | _grant("appointments", "approve reject") | {"approve.authority"}, _SELF),
    "Vice-Chancellor Office": _role("all", "University-wide dashboards and delegated approvals", _BASE | _grant(_EVERY.replace("disciplinary ", "").replace("grievances ", ""), "read") | _grant("reports", "export download print") | _grant("appointments promotions increments transfers leave performance payroll salary retirement", "approve reject forward") | _grant("duties", "create update assign") | {"approve.authority"}, _SELF),
    "Registrar Office": _role("all", "Establishment and service records", _BASE | _grant("persons employees professional recruitment appointments transfers leave attendance promotions retirement documents organization university duties disciplinary grievances", "create read update verify forward archive export download print") | _grant("appointments transfers leave retirement promotions", "approve reject") | _grant("reports", "read export download print") | {"approve.authority", "approve.hr"}, _SELF),
    "Finance Administration": _role("all", "Payroll, salary and benefits", _BASE | _grant("salary payroll increments pension retirement", "create read update verify approve reject export download print") | _grant("employees", "read") | _grant("reports", "read export download print") | {"approve.finance"}, _SELF),
    "Examination Administration": _role("all", "Examination administration", _grant("duties", "create read assign") | _grant("employees", "read"), _SELF),
    "Dean": _role("faculty", "Faculty academic leadership", _grant("employees professional duties leave attendance performance training promotions", "read") | _grant("reports", "read export") | _grant("promotions performance leave", "approve reject recommend forward") | {"approve.dean", "approve.reporting"}, _SELF),
    "HOD": _role("department", "Department leadership", _grant("employees professional attendance performance training leave duties promotions transfers increments", "read") | _grant("duties", "create update assign verify") | _grant("leave performance promotions transfers increments attendance", "recommend approve reject forward verify") | _grant("training promotions performance transfers", "create") | _grant("reports", "read export") | {"approve.hod", "approve.reporting"}, _SELF),
    "Department Administration": _role("department", "Department records", _grant("employees professional attendance leave duties training", "read create update"), _SELF),
    "HR": _role("all", "Human resources", _BASE | _grant("persons employees professional recruitment appointments duties attendance leave increments promotions transfers performance training grievances disciplinary retirement pension documents organization", "create read update delete verify recommend forward assign archive export download print") | _grant("leave increments promotions transfers performance appointments retirement persons", "approve reject") | _grant("salary payroll", "read") | _grant("reports", "read export download print") | {"approve.hr"}, _SELF),
    "Faculty": _role("self", "Teaching staff self-service", _SELF),
    "Employee Self-Service": _role("self", "Own records only", _SELF),
    "Read-Only Auditor": _role("all", "Read and export everything, change nothing", _grant(_EVERY, "read export download print")),
    "Student Portal": _role("self", "Student access to public university information", _BASE),
    # Beyond the fifteen listed levels: statutory selection and screening committees.
    "Committee Member": _role("all", "Selection and screening committee review", _grant("recruitment promotions", "read update recommend approve reject") | {"approve.committee"}, _SELF),
}
