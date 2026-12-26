"""Single source of truth for the database schema (MySQL 8).

Column spec, space separated:  name:type[flags]
  types: s<len> string, t text, i int, n money(14,2), f decimal(10,4), d date, dt datetime,
         tm time, b bool, j json, x encrypted text, ><table> foreign key (BIGINT-free int)
  flags: ! required, ^ unique, =value default
"""

from sqlalchemy import (
    JSON, Boolean, Column, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Table, Text,
    Time, UniqueConstraint, func,
)

from app.db.base import Base
from app.db.types import EncryptedText

GROUPS: dict[str, list[str]] = {}

SPEC: dict[str, dict[str, str]] = {
    "University structure": {
        "universities": "name:s200! code:s40!^ act_reference:s160 established_on:d chancellor_title:s80 address:t website:s200 email:s254 phone:s32 country:s80",
        "campuses": "university_id:>universities! name:s160! code:s40!^ address:t status:s30=active",
        "faculties": "university_id:>universities! campus_id:>campuses name:s160! code:s40!^ faculty_type:s60 status:s30=active",
        "schools": "faculty_id:>faculties! name:s160! code:s40!^ status:s30=active",
        "departments": "faculty_id:>faculties school_id:>schools campus_id:>campuses name:s160! code:s40!^ department_type:s60 status:s30=active",
        "offices": "campus_id:>campuses name:s160! code:s40!^ office_type:s60 status:s30=active",
        "designations": "university_id:>universities name:s120! code:s40!^ hierarchy_level:i category:s60 grade_level:s40 reports_to_id:>designations is_active:b=1",
        "organizational_units": "name:s160! code:s40!^ unit_type:s40! parent_id:>organizational_units is_active:b=1",
        "reporting_relationships": "employee_id:>employees! reports_to_employee_id:>employees! relationship_type:s40! effective_date:d! expiry_date:d",
        "statutory_authorities": "university_id:>universities name:s160! authority_type:s80! powers:t effective_date:d expiry_date:d",
        "committees": "university_id:>universities name:s160! committee_type:s80 effective_date:d expiry_date:d",
        "committee_members": "committee_id:>committees! employee_id:>employees! member_role:s80 start_date:d end_date:d",
    },
    "Personal records": {
        "persons": "first_name:s80! middle_name:s80 last_name:s80! full_legal_name:s250 photograph_key:s512 date_of_birth:d gender:s40 nationality:s80 blood_group:x marital_status:s30 personal_email:s254^ phone:s32 alternate_phone:s32 present_address:t permanent_address:t state:s100 district:s100 mandal:s100 village_town:s100 postal_code:s24 country:s80",
        "person_addresses": "person_id:>persons! address_type:s30! address_line:t! village_town:s100 mandal:s100 district:s100 state:s100 postal_code:s24 country:s80! verification_status:s30=pending",
        "person_contacts": "person_id:>persons! contact_type:s30! contact_value:s254! is_primary:b=0",
        "emergency_contacts": "person_id:>persons! name:s160! relationship:s80 phone:s32! address:t",
        "person_documents": "person_id:>persons! document_type:s80! storage_key:s512 original_filename:s255 verification_status:s30=pending",
        "identity_verifications": "person_id:>persons! verification_type:s80! verification_status:s30!=pending employee_card_number:s60 card_issue_date:d card_expiry_date:d reference_hash:s255 verified_by_user_id:>users verified_at:dt remarks:t",
        "employee_dependents": "employee_id:>employees! name:s160! relationship:s80! date_of_birth:d is_eligible:b=0",
        "employee_nominees": "employee_id:>employees! name:s160! relationship:s80! share_percent:f! nominee_type:s60 contact_number:s32 address:t",
    },
    "Professional records": {
        "employees": "employee_number:s40!^ person_id:>persons!^ official_email:s254^ designation:s120! designation_id:>designations employment_category:s40! employment_status:s30!=active department_id:>departments campus_id:>campuses office_id:>offices pay_level:s40 joining_date:d reporting_employee_id:>employees is_active:b=1",
        "employee_qualifications": "employee_id:>employees! level:s60 qualification:s160! specialization:s160 institution:s200 college_name:s200 completion_year:i score:s30 certificate_number:s100 certificate_key:s512 verification_status:s30=pending",
        "employee_experience": "employee_id:>employees! employer:s200! employer_address:t designation:s120 department:s120 start_date:d! end_date:d total_experience_years:f experience_type:s50 previous_salary:n experience_certificate_key:s512 reason_for_leaving:t verification_status:s30=pending",
        "employee_certifications": "employee_id:>employees! name:s200! issuer:s160 certificate_number:s100 issued_at:d expires_at:d verification_status:s30=pending",
        "employee_skills": "employee_id:>employees! skill_name:s120! skill_category:s80 proficiency:s40",
        "employee_publications": "employee_id:>employees! title:s500! publication_type:s80 journal_or_publisher:s200 published_at:d doi:s160 verification_status:s30=pending",
        "employee_awards": "employee_id:>employees! name:s200! award_type:s80 awarding_body:s160 awarded_at:d description:t",
        "employee_projects": "employee_id:>employees! title:s200! role:s100 start_date:d end_date:d funding_amount:n status:s30=ongoing",
        "employee_memberships": "employee_id:>employees! organization_name:s200! membership_type:s80 membership_number:s80 valid_until:d",
    },
    "Recruitment and appointment": {
        "recruitment_notifications": "reference_number:s80!^ title:s200! description:t opens_at:d! closes_at:d! status:s30!=draft",
        "vacancies": "notification_id:>recruitment_notifications! department_id:>departments designation_id:>designations vacancy_code:s80!^ title:s200! position:s160 job_description:t required_qualifications:t required_experience_years:f vacancy_count:i!=1 employment_category:s50 pay_scale:s120 selection_criteria:t status:s30!=draft",
        "recruitment_candidates": "person_id:>persons! candidate_number:s80!^ application_status:s30!=submitted",
        "job_applications": "vacancy_id:>vacancies! candidate_id:>recruitment_candidates! application_number:s80!^ submitted_at:dt status:s30!=submitted shortlisted_at:dt remarks:t",
        "selection_committees": "vacancy_id:>vacancies! name:s160! members:t scheduled_at:dt examination_details:t minutes_reference:s120",
        "interview_records": "application_id:>job_applications! committee_id:>selection_committees scheduled_at:dt! venue:s200 score:f remarks:t",
        "selection_results": "application_id:>job_applications!^ rank:i marks:f result_status:s30!=pending",
        "appointment_orders": "application_id:>job_applications employee_id:>employees order_number:s100!^ appointment_authority:s160 designation_id:>designations department_id:>departments campus_id:>campuses employment_category:s50! issued_at:d! start_date:d probation_months:i contract_months:i initial_basic:n pay_level:s40 grade_pay:n offer_letter_reference:s120 verification_status:s30=pending status:s30!=draft",
        "employee_joinings": "employee_id:>employees! appointment_order_id:>appointment_orders joining_date:d! joining_report_key:s512 verification_status:s30=pending",
        "probation_records": "employee_id:>employees! start_date:d! end_date:d! performance_evaluation:t hod_recommendation:t hr_recommendation:t extended_to:d confirmation_order:s120 reviewed_by_user_id:>users decision_date:d review_status:s30!=ongoing status:s30=draft",
        "employment_contracts": "employee_id:>employees! contract_number:s100!^ start_date:d! end_date:d terms:t status:s30=active",
    },
    "Duties and authority": {
        "responsibility_categories": "name:s100!^ description:t",
        "duty_master": "name:s160! description:t department_id:>departments designation_id:>designations responsibility_category_id:>responsibility_categories priority:s20!=normal effective_date:d expiry_date:d assigned_authority:s160",
        "employee_duty_assignments": "employee_id:>employees! duty_id:>duty_master! assigned_by_user_id:>users assigned_at:d! due_date:d completed_at:d frequency:s40 status:s30!=pending completion_percent:i=0 remarks:t supervisor_remarks:t evidence_key:s512",
        "approval_authorities": "name:s160! scope:s120! delegated_limit:n",
        "approval_workflows": "authority_id:>approval_authorities name:s160! resource_type:s80! step_order:i! permission_code:s100! status:s30=active",
        "approval_records": "workflow_id:>approval_workflows resource_type:s80! resource_id:i! step_order:i! approver_user_id:>users! decision:s30! decided_at:dt remarks:t",
        "delegation_of_powers": "grantor_user_id:>users! delegate_user_id:>users! permission_code:s100 scope:s120! starts_at:d! ends_at:d! reason:t status:s30=active",
    },
    "User access": {
        "users": "email:s254!^ password_hash:s255! employee_id:>employees^ is_active:b=1 must_change_password:b=0",
        "roles": "name:s80!^ scope:s20!=self description:s200",
        "permissions": "code:s100!^ description:s200!",
        "role_permissions": "role_id:>roles! permission_id:>permissions! scope:s20!=all",
        "user_roles": "user_id:>users! role_id:>roles! expires_at:dt reason:t",
        "user_sessions": "user_id:>users! token_hash:s255!^ expires_at:dt! revoked_at:dt ip_address:s45 user_agent:s512",
        "login_history": "user_id:>users email:s254 occurred_at:dt! success:b! ip_address:s45 user_agent:s512 detail:s120",
        "access_audit_logs": "actor_user_id:>users action:s80! resource_type:s80! resource_id:s80 occurred_at:dt! ip_address:s45",
        "account_security": "user_id:>users!^ mfa_enabled:b=0 mfa_secret_encrypted:x failed_login_count:i=0 locked_until:dt password_changed_at:dt reset_token_hash:s255 reset_expires_at:dt",
        "profile_correction_requests": "employee_id:>employees! field_name:s60! current_value:t requested_value:t! reason:t! status:s30!=draft",
    },
    "Salary and payroll": {
        "salary_structures": "university_id:>universities name:s160! employment_category:s50! pay_level:s40 pay_band:s60 grade_pay:n valid_from:d! valid_until:d",
        "salary_components": "salary_structure_id:>salary_structures! name:s120! component_type:s30! category:s60! calculation_method:s40! value:f! slabs:j is_taxable:b=0",
        "employee_salary": "employee_id:>employees! salary_structure_id:>salary_structures basic_salary:n! pay_level:s40 pay_band:s60 grade_pay:n effective_from:d! effective_until:d approval_status:s30!=draft status:s30=draft",
        "employee_allowances": "employee_id:>employees! component_id:>salary_components allowance_type:s80! amount:n! effective_from:d! effective_until:d",
        "employee_deductions": "employee_id:>employees! component_id:>salary_components deduction_type:s80! amount:n! effective_from:d! effective_until:d",
        "payroll": "payroll_month:i! payroll_year:i! status:s30!=draft payment_date:d approved_by_user_id:>users processed_at:dt",
        "payroll_details": "payroll_id:>payroll! employee_id:>employees! basic_pay:n! allowances:n! overtime:n! arrears:n! bonus:n! deductions:n! tax:n! pension_contribution:n! gross_pay:n! net_pay:n! breakdown:j payment_status:s30!=unpaid",
        "salary_slips": "employee_id:>employees! payroll_detail_id:>payroll_details!^ slip_number:s100!^ generated_at:dt!",
        "salary_revisions": "employee_id:>employees! previous_basic:n! revised_basic:n! effective_date:d! reason:t approval_reference:s120 salary_order:s120 approved_by_user_id:>users",
        "salary_arrears": "employee_id:>employees! salary_revision_id:>salary_revisions from_date:d! to_date:d! amount:n! payroll_id:>payroll status:s30!=pending",
        "bank_payment_records": "employee_id:>employees! payroll_detail_id:>payroll_details! amount:n! payment_date:d payment_reference:s120! status:s30!=pending",
    },
    "Increment and promotion": {
        "increment_policies": "name:s160! calculation_method:s40! calculation_value:f pay_matrix:j employment_category:s50 service_months_required:i!=12 minimum_appraisal_score:f effective_from:d! effective_until:d",
        "increment_eligibility": "employee_id:>employees! policy_id:>increment_policies! eligible_on:d! eligibility_status:s30! reason:t status:s30=active",
        "increment_proposals": "employee_id:>employees! eligibility_id:>increment_eligibility policy_id:>increment_policies current_basic:n proposed_amount:n! effective_date:d! reason:t order_number:s100 status:s30!=draft",
        "increment_approvals": "employee_id:>employees! proposal_id:>increment_proposals! approver_user_id:>users! decision:s30! decided_at:dt remarks:t status:s30=recorded",
        "promotion_policies": "name:s160! promotion_category:s80! from_designation_id:>designations to_designation_id:>designations! service_years_required:f! required_qualification:s160 minimum_appraisal_score:f minimum_publications:i to_pay_level:s40 effective_from:d!",
        "promotion_eligibility": "employee_id:>employees! policy_id:>promotion_policies! eligible_on:d! eligibility_status:s30! verification_notes:t status:s30=active",
        "promotion_proposals": "employee_id:>employees! eligibility_id:>promotion_eligibility promotion_category:s80 proposed_designation_id:>designations! proposed_pay_level:s40 new_reporting_employee_id:>employees proposed_at:d! recommendation:t status:s30!=draft",
        "promotion_committee_records": "employee_id:>employees! proposal_id:>promotion_proposals! committee_id:>committees meeting_date:d! decision:s30! minutes_reference:s120 remarks:t",
        "promotion_orders": "employee_id:>employees! proposal_id:>promotion_proposals order_number:s100!^ effective_date:d! designation_id:>designations! pay_level:s40",
        "designation_history": "employee_id:>employees! designation_id:>designations designation_name:s120! start_date:d! end_date:d order_reference:s120",
    },
    "Attendance and leave": {
        "employee_attendance": "employee_id:>employees! attendance_date:d! check_in:tm check_out:tm working_minutes:i overtime_minutes:i late_minutes:i early_departure_minutes:i status:s30!=present source:s40=manual verified_by_user_id:>users",
        "attendance_corrections": "employee_id:>employees! attendance_id:>employee_attendance! requested_check_in:tm requested_check_out:tm reason:t! status:s30!=draft",
        "leave_types": "name:s100!^ annual_entitlement:f! carry_forward_limit:f requires_document:b=0 is_paid:b=1",
        "employee_leave_balances": "employee_id:>employees! leave_type_id:>leave_types! leave_year:i! opening_balance:f!=0 accrued:f!=0 used:f!=0 available:f!=0",
        "leave_applications": "employee_id:>employees! leave_type_id:>leave_types! start_date:d! end_date:d! days_requested:f reason:t document_key:s512 status:s30!=draft",
        "leave_approvals": "employee_id:>employees! application_id:>leave_applications! approver_user_id:>users! decision:s30! decided_at:dt remarks:t status:s30=recorded",
        "holiday_calendar": "holiday_date:d! name:s160! campus_id:>campuses",
        "overtime_records": "employee_id:>employees! work_date:d! hours:f! approved_amount:n status:s30!=pending",
    },
    "Performance and training": {
        "appraisal_cycles": "name:s160! cycle_type:s40 start_date:d! end_date:d! status:s30!=open",
        "appraisal_criteria": "name:s160! description:t weight:f!",
        "employee_appraisals": "employee_id:>employees! cycle_id:>appraisal_cycles! reviewer_user_id:>users self_assessment:t reviewer_assessment:t overall_score:f improvement_plan:t acknowledged_at:dt status:s30!=draft",
        "appraisal_scores": "employee_id:>employees! appraisal_id:>employee_appraisals! criterion_id:>appraisal_criteria! score:f! comments:t",
        "training_programs": "title:s200! provider:s160 category:s80 start_date:d end_date:d duration_hours:f budget:n approval_authority:s160",
        "employee_training": "employee_id:>employees! program_id:>training_programs! completion_status:s30!=enrolled assessment_result:s80 certification:s200 expenditure:n approved_by:s160 certificate_key:s512 status:s30=active",
        "professional_development": "employee_id:>employees! activity_type:s80! title:s200! completed_at:d evidence_key:s512",
    },
    "Transfers and discipline": {
        "transfer_requests": "employee_id:>employees! transfer_type:s40! current_campus_id:>campuses new_campus_id:>campuses current_department_id:>departments new_department_id:>departments current_designation_id:>designations new_designation_id:>designations external_institution:s200 reason:t! recommendation:t effective_date:d! requested_by_user_id:>users status:s30!=draft",
        "transfer_orders": "employee_id:>employees! request_id:>transfer_requests! order_number:s100!^ effective_date:d! joining_confirmed_at:d handover_reference:s120",
        "employee_disciplinary_records": "employee_id:>employees! case_number:s100!^ case_type:s80! opened_at:d! complaint:x employee_response:x supporting_document_key:s512 decision:x appeal:x final_resolution:x affects_increment:b=0 status:s30!=open confidentiality_level:s30!=confidential",
        "employee_inquiries": "employee_id:>employees! disciplinary_record_id:>employee_disciplinary_records inquiry_number:s100!^ inquiry_officer_user_id:>users opened_at:d! findings:x recommendation:x status:s30!=open",
        "employee_grievances": "employee_id:>employees! reference_number:s100^ submitted_at:dt category:s80 description:x! assigned_to_user_id:>users status:s30!=submitted",
        "grievance_resolutions": "employee_id:>employees! grievance_id:>employee_grievances! resolved_by_user_id:>users resolved_at:dt resolution:x! appeal_deadline:d",
    },
    "Retirement and exit": {
        "retirement_eligibility": "employee_id:>employees!^ expected_retirement_date:d! retirement_age:i! service_commencement_date:d qualifying_service_years:f pension_eligible:b=0 service_verified:b=0 status:s30!=upcoming",
        "retirement_cases": "employee_id:>employees! case_number:s100!^ retirement_type:s40! retirement_date:d! dob_verified:b=0 appointment_verified:b=0 service_history_verified:b=0 leave_verified:b=0 salary_verified:b=0 pension_verified:b=0 gratuity_verified:b=0 dues_verified:b=0 order_number:s100 service_certificate_number:s100 retiree_contact:t directory_consent:b=0 status:s30!=draft",
        "retirement_clearances": "employee_id:>employees! retirement_case_id:>retirement_cases! clearance_type:s80! status:s30!=pending cleared_by_user_id:>users cleared_at:d remarks:t",
        "pension_records": "employee_id:>employees! retirement_case_id:>retirement_cases pension_reference:s100!^ monthly_amount:n effective_from:d last_paid_on:d total_paid:n status:s30!=pending",
        "gratuity_records": "employee_id:>employees! retirement_case_id:>retirement_cases service_years:f! eligible_amount:n approved_amount:n status:s30!=pending",
        "provident_fund_records": "employee_id:>employees! retirement_case_id:>retirement_cases account_reference:s100! employee_contribution:n employer_contribution:n balance:n",
        "employee_exit_records": "employee_id:>employees! exit_type:s40! effective_date:d! reason:t order_reference:s120 status:s30!=draft",
        "final_settlements": "employee_id:>employees! exit_record_id:>employee_exit_records! settlement_reference:s100!^ gratuity:n leave_encashment:n provident_fund:n insurance:n other_benefits:n gross_amount:n! deductions:n! net_amount:n! status:s30!=pending",
        "employee_service_history": "employee_id:>employees! event_type:s60! effective_date:d! reference:s120 details:t",
    },
    "Documents and reporting": {
        "document_categories": "name:s120!^ retention_years:i confidentiality_level:s30!=internal",
        "document_registry": "category_id:>document_categories employee_id:>employees person_id:>persons document_type:s100! storage_key:s512! original_filename:s255 sha256:s64 uploaded_by_user_id:>users uploaded_at:dt! verification_status:s30=pending",
        "generated_reports": "report_type:s100! format:s20! generated_by_user_id:>users generated_at:dt! row_count:i",
        "notifications": "user_id:>users! title:s200! body:t! channel:s30!=in_app dedupe_key:s160 read_at:dt emailed_at:dt",
        "system_settings": "setting_key:s120!^ setting_value:t value_type:s30!=string is_sensitive:b=0 description:s200",
        "audit_logs": "actor_user_id:>users action:s80! resource_type:s80! resource_id:s80 details:t",
        "data_retention_policies": "record_type:s100!^ retention_years:i! archive_after_years:i legal_basis:s200",
    },
}

UNIQUE = {
    "role_permissions": ("role_id", "permission_id"),
    "user_roles": ("user_id", "role_id"),
    "employee_attendance": ("employee_id", "attendance_date"),
    "employee_leave_balances": ("employee_id", "leave_type_id", "leave_year"),
    "payroll": ("payroll_month", "payroll_year"),
    "payroll_details": ("payroll_id", "employee_id"),
}


def _type(code: str):
    fixed = {"t": Text, "i": Integer, "d": Date, "tm": Time, "b": Boolean, "j": JSON, "x": EncryptedText}
    if code in fixed:
        return fixed[code]()
    if code == "n":
        return Numeric(14, 2)
    if code == "f":
        return Numeric(14, 4)
    if code == "dt":
        return DateTime()
    return String(int(code[1:]))


def _column(spec: str) -> Column:
    name, rest = spec.split(":", 1)
    default = None
    if "=" in rest:
        rest, default = rest.split("=", 1)
    required, unique = "!" in rest, "^" in rest
    code = rest.replace("!", "").replace("^", "")
    args = [name]
    if code.startswith(">"):
        args += [Integer(), ForeignKey(f"{code[1:]}.id", ondelete="CASCADE" if name in ("role_id", "permission_id") else "RESTRICT", use_alter=code[1:] == "users", name=None)]
    else:
        args.append(_type(code))
    kwargs: dict = {"nullable": not required, "unique": unique}
    if default is not None:
        value = bool(int(default)) if code == "b" else int(default) if code == "i" else default
        kwargs["default"] = value
    return Column(*args, **kwargs)


def _build() -> None:
    for group, tables in SPEC.items():
        GROUPS[group] = list(tables)
        for name, columns in tables.items():
            extra = []
            if name in UNIQUE:
                extra.append(UniqueConstraint(*UNIQUE[name], name=f"uq_{name}"))
            table = Table(
                name, Base.metadata,
                Column("id", Integer, primary_key=True, autoincrement=True),
                *[_column(part) for part in columns.split()],
                Column("created_at", DateTime, nullable=False, server_default=func.now()),
                Column("updated_at", DateTime, nullable=False, server_default=func.now(), onupdate=func.now()),
                *extra,
            )
            if "status" in table.c:
                Index(f"ix_{name}_status", table.c.status)


_build()
