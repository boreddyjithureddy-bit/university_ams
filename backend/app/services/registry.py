"""Every table exposed through the API: its module, label and write rules."""

from dataclasses import dataclass, field

from app.models import T


@dataclass(frozen=True)
class Resource:
    name: str
    module: str
    label: str
    readonly: bool = False  # written only by workflows / system actions
    deletable: bool = False  # drafts and reference data; official records are archived instead
    workflow: str | None = None
    self_create: bool = False
    self_update: frozenset = field(default_factory=frozenset)  # columns an owner may change

    @property
    def table(self):
        return T[self.name]


RESOURCES: dict[str, Resource] = {}


def _add(module: str, names: str, **options):
    for name in names.split():
        label = name.replace("_", " ").title().replace("Duty Master", "Duties")
        RESOURCES[name] = Resource(name, module, label, **options)


def _cols(text: str) -> frozenset:
    return frozenset(text.split())


_add("university", "universities campuses faculties schools departments offices statutory_authorities committees committee_members holiday_calendar", deletable=True)
_add("organization", "designations organizational_units reporting_relationships", deletable=True)
_add("persons", "persons", self_update=_cols("personal_email phone alternate_phone present_address village_town mandal district state postal_code country marital_status blood_group"))
_add("persons", "person_addresses person_contacts emergency_contacts", deletable=True, self_create=True,
     self_update=_cols("address_type address_line village_town mandal district state postal_code country contact_type contact_value is_primary name relationship phone address"))
_add("persons", "identity_verifications")
_add("persons", "employee_dependents employee_nominees", deletable=True)
_add("employees", "employees")
_add("employees", "employee_service_history", readonly=True)
_add("persons", "profile_correction_requests", deletable=True, workflow="profile_correction", self_create=True, self_update=_cols("field_name current_value requested_value reason"))
_add("professional", "employee_qualifications employee_experience employee_certifications employee_publications", self_create=True)
_add("professional", "employee_skills employee_awards employee_projects employee_memberships", deletable=True, self_create=True,
     self_update=_cols("skill_name skill_category proficiency name award_type awarding_body awarded_at description title role start_date end_date funding_amount status organization_name membership_type membership_number valid_until"))
_add("recruitment", "recruitment_notifications vacancies recruitment_candidates job_applications selection_committees interview_records", deletable=True)
_add("recruitment", "selection_results", deletable=True)
_add("appointments", "appointment_orders", workflow="appointment", deletable=True)
_add("appointments", "probation_records", workflow="probation")
_add("appointments", "employee_joinings employment_contracts")
_add("duties", "responsibility_categories duty_master", deletable=True)
_add("duties", "employee_duty_assignments", self_update=_cols("status completion_percent remarks completed_at"))
_add("permissions", "approval_authorities approval_workflows delegation_of_powers", deletable=True)
_add("permissions", "approval_records", readonly=True)
_add("salary", "salary_structures salary_components", deletable=True)
_add("salary", "employee_salary", workflow="salary", deletable=True)
_add("salary", "employee_allowances employee_deductions", deletable=True)
_add("salary", "salary_revisions salary_arrears", readonly=True)
_add("payroll", "payroll", readonly=True, workflow="payroll")
_add("payroll", "payroll_details salary_slips bank_payment_records", readonly=True)
_add("payroll", "overtime_records")
_add("increments", "increment_policies", deletable=True)
_add("increments", "increment_eligibility increment_approvals", readonly=True)
_add("increments", "increment_proposals", workflow="increment", deletable=True)
_add("promotions", "promotion_policies", deletable=True)
_add("promotions", "promotion_eligibility promotion_orders designation_history", readonly=True)
_add("promotions", "promotion_proposals", workflow="promotion", deletable=True)
_add("promotions", "promotion_committee_records")
_add("attendance", "employee_attendance")
_add("attendance", "attendance_corrections", workflow="attendance_correction", deletable=True, self_create=True, self_update=_cols("attendance_id requested_check_in requested_check_out reason"))
_add("leave", "leave_types", deletable=True)
_add("leave", "employee_leave_balances")
_add("leave", "leave_applications", workflow="leave", deletable=True, self_create=True, self_update=_cols("leave_type_id start_date end_date reason"))
_add("leave", "leave_approvals", readonly=True)
_add("performance", "appraisal_cycles appraisal_criteria", deletable=True)
_add("performance", "employee_appraisals", workflow="appraisal", deletable=True, self_update=_cols("self_assessment"))
_add("performance", "appraisal_scores", deletable=True)
_add("training", "training_programs professional_development", deletable=True)
_add("training", "employee_training")
_add("transfers", "transfer_requests", workflow="transfer", deletable=True)
_add("transfers", "transfer_orders", readonly=False)
_add("disciplinary", "employee_disciplinary_records employee_inquiries")
_add("grievances", "employee_grievances", self_create=True)
_add("grievances", "grievance_resolutions")
_add("retirement", "retirement_eligibility", readonly=True)
_add("retirement", "retirement_cases", workflow="retirement", deletable=True)
_add("retirement", "retirement_clearances")
_add("retirement", "employee_exit_records", workflow="exit", deletable=True)
_add("retirement", "final_settlements")
_add("pension", "pension_records gratuity_records provident_fund_records")
_add("documents", "document_categories", deletable=True)
_add("documents", "person_documents", self_create=False)
_add("documents", "document_registry generated_reports", readonly=True)
_add("notifications", "notifications", readonly=True)
_add("settings", "system_settings data_retention_policies", deletable=True)
_add("audit", "audit_logs access_audit_logs login_history", readonly=True)

# Columns maintained by the system; never accepted from API clients.
SYSTEM_COLUMNS = {
    "id", "created_at", "updated_at", "storage_key", "sha256", "uploaded_at", "uploaded_by_user_id",
    "approved_by_user_id", "verified_by_user_id", "verified_at", "reviewed_by_user_id",
    "assigned_by_user_id", "requested_by_user_id", "resolved_by_user_id", "reviewer_user_id",
    "grantor_user_id", "certificate_key", "experience_certificate_key", "evidence_key", "document_key",
    "supporting_document_key", "joining_report_key", "photograph_key", "processed_at", "submitted_at",
    "shortlisted_at", "acknowledged_at",
}
SYSTEM_BY_TABLE = {
    "leave_applications": {"days_requested"},
    "employee_attendance": {"working_minutes", "overtime_minutes", "late_minutes", "early_departure_minutes"},
    "increment_proposals": {"order_number", "current_basic"},
    "retirement_cases": {"order_number", "service_certificate_number"},
    "employees": {"is_active"},
    "employee_salary": {"approval_status"},
    "employee_appraisals": {"overall_score"},
}

STATUS_CHOICES = {
    "appointment_orders.status": [], "employee_duty_assignments.status": ["pending", "in_progress", "completed", "rejected", "reassigned", "cancelled"],
}
CHOICES = {
    "gender": ["Female", "Male", "Non-binary", "Prefer not to say"],
    "marital_status": ["Single", "Married", "Widowed", "Divorced", "Prefer not to say"],
    "employment_category": ["Permanent", "Temporary", "Contract", "Probationary", "Visiting faculty", "Guest faculty", "Part-time", "Project", "Research fellow", "Consultant", "Outsourced"],
    "employees.employment_status": ["active", "probation", "on_leave", "suspended", "retired", "resigned", "separated", "deceased"],
    "verification_status": ["pending", "verified", "rejected"],
    "priority": ["low", "normal", "high", "urgent"],
    "salary_components.component_type": ["earning", "deduction", "tax", "pension"],
    "salary_components.calculation_method": ["fixed", "percent_of_basic", "percent_of_gross", "slab"],
    "salary_components.category": ["Dearness allowance", "House rent allowance", "Transport allowance", "Medical allowance", "Special allowance", "Academic allowance", "Research allowance", "Other allowance", "Statutory deduction", "Tax deduction", "Pension contribution", "Other deduction"],
    "increment_policies.calculation_method": ["percentage", "fixed", "pay_matrix", "grade", "performance", "contractual", "special"],
    "promotion_category": ["Regular", "Seniority-based", "Merit-based", "Departmental", "Academic career advancement", "Administrative", "Selection-based", "Time-bound progression", "Special"],
    "transfer_type": ["Interdepartmental", "Intercampus", "Interinstitutional"],
    "retirement_type": ["Superannuation", "Voluntary retirement", "Death in service", "Invalidation"],
    "exit_type": ["Voluntary retirement", "Resignation", "Contract expiry", "Superannuation", "Death in service", "Termination", "Dismissal", "Other"],
    "clearance_type": ["Department", "Finance", "HR", "Library", "IT", "Stores"],
    "employee_attendance.status": ["present", "absent", "half_day", "on_leave", "holiday", "weekly_off", "on_duty"],
    "employee_attendance.source": ["manual", "biometric", "digital", "import"],
    "employee_duty_assignments.status": STATUS_CHOICES["employee_duty_assignments.status"],
    "employee_duty_assignments.frequency": ["once", "daily", "weekly", "monthly", "quarterly", "annual"],
    "employee_grievances.status": ["submitted", "assigned", "investigating", "resolved", "appealed", "closed"],
    "employee_disciplinary_records.status": ["open", "investigating", "decided", "appealed", "closed"],
    "employee_inquiries.status": ["open", "in_progress", "completed"],
    "retirement_clearances.status": ["pending", "cleared", "blocked"],
    "recruitment_notifications.status": ["draft", "published", "closed"],
    "vacancies.status": ["draft", "open", "closed", "filled"],
    "job_applications.status": ["submitted", "shortlisted", "interviewed", "selected", "rejected", "appointed", "withdrawn"],
    "selection_results.result_status": ["pending", "selected", "waitlisted", "rejected"],
    "unit_type": ["university", "campus", "chancellor_office", "vc_office", "central_office", "faculty", "school", "department", "office", "research_centre", "affiliated_college"],
    "confidentiality_level": ["public", "internal", "confidential", "restricted"],
    "employee_training.completion_status": ["enrolled", "completed", "failed", "withdrawn"],
    "value_type": ["string", "number", "json"],
    "channel": ["in_app", "email"],
}

# Verification columns need <module>.verify and may never be set on one's own record.
VERIFY_COLUMNS = {"verification_status", "service_verified"}


def choices(table_name: str, column_name: str):
    return CHOICES.get(f"{table_name}.{column_name}") or CHOICES.get(column_name)
