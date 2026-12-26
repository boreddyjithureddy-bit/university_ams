"""Reference data every installation needs, the first administrator, and optional sample data.

    python -m app.seed            roles, permissions, hierarchy, leave types, policies, administrator
    python -m app.seed --sample   also a sample university with one login per access level
"""

import json
import os
import sys
from datetime import date, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import T
from app.permissions.roles import ACTIONS, ALL, ROLES
from app.services.accounts import create_user, role_ids
from app.services.common import add_months, history, insert
from app.utils.settings import DEFAULTS
from app.workflows.engine import WORKFLOWS

LEVELS = {
    1: ("University head", ["Chancellor", "Chancellor Secretariat", "Pro-Chancellor", "Pro-Chancellor Secretariat"]),
    2: ("Executive administration", ["Vice-Chancellor", "Pro-Vice-Chancellor", "Vice-Chancellor Secretariat", "Executive Assistant", "Special Officer"]),
    3: ("Central administration", ["Registrar", "Additional Registrar", "Joint Registrar", "Deputy Registrar", "Assistant Registrar", "Finance Officer", "Controller of Examinations", "Chief Information Officer", "University Librarian", "Legal Advisor", "Director of Administration"]),
    4: ("Academic leadership", ["Dean", "Associate Dean", "Deputy Dean", "Faculty Coordinator", "Director of School", "Head of Department", "Deputy HOD", "Department Coordinator"]),
    5: ("Teaching staff", ["Professor", "Associate Professor", "Assistant Professor", "Senior Lecturer", "Lecturer", "Visiting Professor", "Adjunct Faculty", "Guest Faculty", "Teaching Fellow", "Teaching Assistant"]),
    6: ("Administrative and technical", ["Administrative Officer", "Section Officer", "Superintendent", "Office Manager", "Accounts Officer", "HR Officer", "Technical Officer", "Laboratory In-charge", "Research Officer", "Examination Officer", "Senior Assistant", "Junior Assistant", "Senior Clerk", "Junior Clerk", "Data Entry Operator", "Office Assistant"]),
    7: ("Supporting staff", ["Laboratory Assistant", "Library Assistant", "Technical Assistant", "Electrician", "Mechanic", "Driver", "Security Supervisor", "Security Guard", "Housekeeping Supervisor", "Housekeeping Staff", "Maintenance Worker", "Office Attendant", "Other Support Personnel"]),
}
LEAVE_TYPES = [("Casual leave", 12, 0, False), ("Earned leave", 30, 300, False), ("Medical leave", 10, 60, True),
               ("Maternity leave", 180, 0, True), ("Paternity leave", 15, 0, True), ("Academic leave", 15, 0, False),
               ("Study leave", 0, 0, True), ("Extraordinary leave", 0, 0, False), ("Special leave", 5, 0, False),
               ("Compensatory leave", 0, 0, False)]
CATEGORIES = ["Administrative", "Academic", "Financial", "Research", "Student management", "Examination management",
              "Employee management", "Infrastructure management", "Compliance", "Supervisory", "Decision-making", "Reporting"]


def ensure(db, table: str, match: dict, values: dict | None = None) -> int:
    t = T[table]
    statement = select(t.c.id)
    for key, value in match.items():
        statement = statement.where(t.c[key] == value)
    found = db.execute(statement).scalar()
    return found or insert(db, table, **match, **(values or {}))


def seed_reference(db):
    permission_ids = {}
    for code in sorted(ALL):
        module, action = code.split(".")
        permission_ids[code] = ensure(db, "permissions", {"code": code}, {"description": f"{action.title()} {module}"})
    rp = T["role_permissions"]
    for name, (scope, description, grants) in ROLES.items():
        role_id = ensure(db, "roles", {"name": name}, {"scope": scope, "description": description})
        db.execute(rp.delete().where(rp.c.role_id == role_id))
        db.execute(rp.insert(), [{"role_id": role_id, "permission_id": permission_ids[c], "scope": s} for c, s in grants.items()])
    for level, (category, names) in LEVELS.items():
        for index, name in enumerate(names, start=1):
            ensure(db, "designations", {"code": f"L{level}-{index:02d}"}, {"name": name, "hierarchy_level": level, "category": category})
    for name, entitlement, carry, document in LEAVE_TYPES:
        ensure(db, "leave_types", {"name": name}, {"annual_entitlement": entitlement, "carry_forward_limit": carry,
                                                  "requires_document": document, "is_paid": name != "Extraordinary leave"})
    for name in CATEGORIES:
        ensure(db, "responsibility_categories", {"name": name})
    for name, workflow in WORKFLOWS.items():
        t = T["approval_workflows"]
        if not db.execute(select(t.c.id).where(t.c.resource_type == name)).first():
            for order, (label, capability) in enumerate(workflow.steps, start=1):
                insert(db, "approval_workflows", name=label, resource_type=name, step_order=order, permission_code=capability)
    for key, (value, kind, description) in DEFAULTS.items():
        ensure(db, "system_settings", {"setting_key": key}, {
            "setting_value": json.dumps(value) if kind == "json" else str(value), "value_type": kind, "description": description})
    for name, years, confidentiality in (("Service records", 75, "confidential"), ("Appointment documents", 75, "confidential"),
                                         ("Identity and address proofs", 10, "restricted"), ("Signed agreements", 15, "confidential"),
                                         ("Certificates", 75, "internal"), ("Other documents", 7, "internal")):
        ensure(db, "document_categories", {"name": name}, {"retention_years": years, "confidentiality_level": confidentiality})


def seed_admin(db):
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        raise RuntimeError("Set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD before seeding")
    users = T["users"]
    found = db.execute(select(users.c.id).where(users.c.email == settings.bootstrap_admin_email)).scalar()
    if found:
        ensure(db, "user_roles", {"user_id": found, "role_id": role_ids(db, ["System Super Administrator"])[0]})
        print(f"Administrator {settings.bootstrap_admin_email} already exists; password unchanged")
        return
    create_user(db, settings.bootstrap_admin_email, settings.bootstrap_admin_password, ["System Super Administrator"], None, must_change=False)
    print(f"Created administrator {settings.bootstrap_admin_email}")


SAMPLE_STAFF = [
    # number, first, last, designation, role, department, basic, born, joined
    ("EMP001", "Ananya", "Rao", "Chancellor", "Chancellor Office", None, 250000, 1968, 2018),
    ("EMP002", "Vikram", "Iyer", "Vice-Chancellor", "Vice-Chancellor Office", None, 225000, 1970, 2019),
    ("EMP003", "Meera", "Nair", "Registrar", "Registrar Office", None, 180000, 1975, 2016),
    ("EMP004", "Suresh", "Reddy", "Finance Officer", "Finance Administration", None, 170000, 1978, 2017),
    ("EMP005", "Farah", "Khan", "HR Officer", "HR", None, 90000, 1985, 2020),
    ("EMP006", "Joseph", "Mathew", "Controller of Examinations", "Examination Administration", None, 165000, 1974, 2015),
    ("EMP007", "Lakshmi", "Menon", "Dean", "Dean", "CSE", 185000, 1972, 2012),
    ("EMP008", "Arjun", "Sharma", "Head of Department", "HOD", "CSE", 160000, 1976, 2014),
    ("EMP009", "Priya", "Das", "Assistant Professor", "Faculty", "CSE", 70000, 1990, 2021),
    ("EMP010", "Ravi", "Kumar", "Office Assistant", "Employee Self-Service", "CSE", 30000, 1967, 2009),
    ("EMP011", "Nisha", "Verma", "Section Officer", "Department Administration", "CSE", 60000, 1988, 2019),
    ("EMP012", "Deepak", "Joshi", "Professor", "Committee Member", "MATH", 175000, 1966, 2008),
]


def seed_sample(db, password: str):
    university = ensure(db, "universities", {"code": "SAMPLE"}, {"name": "Sample State University", "country": "India"})
    campus = ensure(db, "campuses", {"code": "MAIN"}, {"university_id": university, "name": "Main Campus"})
    faculty = ensure(db, "faculties", {"code": "FENG"}, {"university_id": university, "campus_id": campus, "name": "Faculty of Engineering and Science"})
    school = ensure(db, "schools", {"code": "SCOMP"}, {"faculty_id": faculty, "name": "School of Computing"})
    departments = {
        "CSE": ensure(db, "departments", {"code": "CSE"}, {"faculty_id": faculty, "school_id": school, "campus_id": campus, "name": "Computer Science and Engineering"}),
        "MATH": ensure(db, "departments", {"code": "MATH"}, {"faculty_id": faculty, "campus_id": campus, "name": "Mathematics"}),
    }
    root = ensure(db, "organizational_units", {"code": "UNI"}, {"name": "Sample State University", "unit_type": "university"})
    for code, name, kind in (("CHO", "Chancellor Secretariat", "chancellor_office"), ("VCO", "Vice-Chancellor Secretariat", "vc_office"),
                             ("REG", "Registrar Office", "central_office"), ("FIN", "Finance Office", "central_office"),
                             ("EXM", "Examination Branch", "central_office"), ("LIB", "University Library", "central_office"),
                             ("RES", "Research Centre", "research_centre")):
        ensure(db, "organizational_units", {"code": code}, {"name": name, "unit_type": kind, "parent_id": root})
    designations = dict(db.execute(select(T["designations"].c.name, T["designations"].c.id)).all())
    structure = ensure(db, "salary_structures", {"name": "Standard scale"}, {"university_id": university, "employment_category": "Permanent", "valid_from": date(2020, 1, 1)})
    for name, kind, method, value, slabs, category in (
            ("Dearness allowance", "earning", "percent_of_basic", 50, None, "Dearness allowance"),
            ("House rent allowance", "earning", "percent_of_basic", 18, None, "House rent allowance"),
            ("Transport allowance", "earning", "fixed", 3600, None, "Transport allowance"),
            ("Pension contribution", "pension", "percent_of_basic", 10, None, "Pension contribution"),
            ("Income tax", "tax", "slab", 0, [{"up_to": 60000, "rate": 0}, {"up_to": 150000, "rate": 10}, {"rate": 20}], "Tax deduction")):
        ensure(db, "salary_components", {"salary_structure_id": structure, "name": name}, {"component_type": kind, "calculation_method": method, "value": value, "slabs": slabs, "category": category})
    employees = {}
    for number, first, last, designation, role, department, basic, born, joined in SAMPLE_STAFF:
        e = T["employees"]
        found = db.execute(select(e.c.id).where(e.c.employee_number == number)).scalar()
        if not found:
            email = f"{first.lower()}.{last.lower()}@sample.example.edu"
            person = insert(db, "persons", first_name=first, last_name=last, full_legal_name=f"{first} {last}", date_of_birth=date(born, 3, 15), country="India")
            found = insert(db, "employees", employee_number=number, person_id=person, official_email=email, designation=designation,
                           designation_id=designations[designation], employment_category="Permanent", department_id=departments.get(department),
                           campus_id=campus, joining_date=date(joined, 7, 1))
            history(db, found, "joining", date(joined, 7, 1), number)
            insert(db, "employee_salary", employee_id=found, salary_structure_id=structure, basic_salary=basic, effective_from=date(joined, 7, 1), approval_status="approved", status="approved")
            create_user(db, email, password, [role], found, must_change=False)
        employees[number] = found
    for number, manager in (("EMP009", "EMP008"), ("EMP010", "EMP008"), ("EMP011", "EMP008"), ("EMP008", "EMP007"), ("EMP007", "EMP002"), ("EMP002", "EMP001")):
        db.execute(T["employees"].update().where(T["employees"].c.id == employees[number]).values(reporting_employee_id=employees[manager]))
    duty = ensure(db, "duty_master", {"name": "Submit monthly department report"}, {"department_id": departments["CSE"], "priority": "high"})
    ensure(db, "employee_duty_assignments", {"employee_id": employees["EMP009"], "duty_id": duty}, {"assigned_at": date.today(), "due_date": date.today() + timedelta(days=14)})
    ensure(db, "increment_policies", {"name": "Annual increment 3%"}, {"calculation_method": "percentage", "calculation_value": 3, "service_months_required": 12, "effective_from": date(2020, 1, 1)})
    ensure(db, "promotion_policies", {"name": "Assistant to Associate Professor"}, {"promotion_category": "Academic career advancement", "from_designation_id": designations["Assistant Professor"], "to_designation_id": designations["Associate Professor"], "service_years_required": 4, "effective_from": date(2020, 1, 1)})
    notice = ensure(db, "recruitment_notifications", {"reference_number": "REC-SAMPLE-1"}, {"title": "Faculty recruitment", "opens_at": date.today(), "closes_at": add_months(date.today(), 1), "status": "published"})
    ensure(db, "vacancies", {"vacancy_code": "VAC-CSE-1"}, {"notification_id": notice, "department_id": departments["CSE"], "designation_id": designations["Lecturer"], "title": "Lecturer in Computer Science", "vacancy_count": 2, "status": "open"})
    ensure(db, "training_programs", {"title": "Cybersecurity awareness"}, {"category": "Cybersecurity training", "start_date": date.today() + timedelta(days=7)})


def seed(sample: bool = False):
    with SessionLocal() as db:
        seed_reference(db)
        seed_admin(db)
        if sample:
            password = os.environ.get("SAMPLE_USER_PASSWORD") or settings.bootstrap_admin_password
            seed_sample(db, password)
        db.commit()


if __name__ == "__main__":
    seed("--sample" in sys.argv)
