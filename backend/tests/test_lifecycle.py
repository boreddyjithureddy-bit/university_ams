"""Recruitment to retirement, through the approval chains."""

from datetime import date, timedelta


def approve(users, path, *approvers):
    state = None
    for who in approvers:
        state = users[who].post(f"{path}/approve", {"remarks": f"approved by {who}"})
    assert state["status"] == "approved", state
    return state


def next_monday():
    day = date.today() + timedelta(days=7)
    return day - timedelta(days=day.weekday())


def first(api, path):
    return api.get(path)["items"][0]


def test_leave(users):
    faculty = users["faculty"]
    casual = next(t for t in faculty.get("/api/leave/leave_types")["items"] if t["name"] == "Casual leave")
    start = next_monday()
    if start.year != (start + timedelta(days=1)).year:
        start += timedelta(days=7)
    request = faculty.post("/api/leave/leave_applications", {"employee_id": faculty.me["employee_id"], "leave_type_id": casual["id"],
                                                              "start_date": str(start), "end_date": str(start + timedelta(days=1)), "reason": "Family"})
    path = f"/api/leave/leave_applications/{request['id']}"
    faculty.post(f"{path}/submit")
    faculty.post(f"{path}/approve", {}, expect=403)
    assert users["hod"].get("/api/approvals/inbox")
    approve(users, path, "hod", "hod", "hr", "registrar")
    balance = first(faculty, f"/api/leave/employee_leave_balances?leave_type_id={casual['id']}")
    assert float(balance["used"]) >= 1
    assert faculty.get("/api/me/notifications")["unread"]


def test_salary_payroll_and_slip(users):
    finance, admin = users["finance"], users["admin"]
    today = date.today()
    result = finance.post("/api/payroll/run", {"month": today.month, "year": today.year})
    assert result["employees"] >= 12
    path = f"/api/payroll/payroll/{result['payroll_id']}"
    finance.post(f"{path}/submit")
    finance.post(f"{path}/approve", {}, expect=403)  # submitter may not approve a financial request
    finance.post("/api/payroll/run", {"month": today.month, "year": today.year}, expect=409)
    admin.post(f"{path}/approve", {"remarks": "verified"})
    users["vc"].post(f"{path}/approve", {"remarks": "approved"})
    finance.post(f"/api/payroll/{result['payroll_id']}/pay", {"payment_date": str(today), "reference": "NEFT1"})
    staff = users["staff"]
    slip = first(staff, "/api/payroll/salary_slips")
    assert staff.get(f"/api/payroll/salary_slips/{slip['id']}/pdf").startswith(b"%PDF")
    other = first(users["faculty"], "/api/payroll/salary_slips")
    staff.get(f"/api/payroll/salary_slips/{other['id']}/pdf", expect=404)


def test_increment(users):
    hr, admin = users["hr"], users["admin"]
    policy = first(hr, "/api/increments/increment_policies")
    assert hr.post(f"/api/increments/increment_policies/{policy['id']}/eligibility")
    assert hr.post(f"/api/increments/increment_policies/{policy['id']}/propose")["created"]
    employee = users["faculty"].me["employee_id"]
    proposal = first(admin, f"/api/increments/increment_proposals?employee_id={employee}")
    path = f"/api/increments/increment_proposals/{proposal['id']}"
    admin.post(f"{path}/submit")
    approve(users, path, "hod", "hr", "finance", "vc")
    revision = first(admin, f"/api/salary/salary_revisions?employee_id={employee}")
    assert float(revision["revised_basic"]) == float(revision["previous_basic"]) * 1.03


def test_promotion(users):
    admin = users["admin"]
    policy = first(admin, "/api/promotions/promotion_policies")
    listing = admin.post(f"/api/promotions/promotion_policies/{policy['id']}/eligibility")
    employee = users["faculty"].me["employee_id"]
    assert any(item["employee_id"] == employee for item in listing)
    proposal = admin.post("/api/promotions/promotion_proposals", {
        "employee_id": employee, "proposed_designation_id": policy["to_designation_id"], "proposed_at": str(date.today()),
        "promotion_category": policy["promotion_category"]})
    path = f"/api/promotions/promotion_proposals/{proposal['id']}"
    admin.post(f"{path}/submit")
    approve(users, path, "hod", "dean", "hr", "committee", "vc")
    assert admin.get(f"/api/employees/employees/{employee}")["designation"] == "Associate Professor"
    assert users["faculty"].get("/api/promotions/designation_history")["total"] >= 2
    assert users["faculty"].get("/api/promotions/promotion_orders")["total"] == 1


def test_transfer(users):
    admin = users["admin"]
    employee = users["staff"].me["employee_id"]
    maths = next(d for d in admin.get("/api/university/departments")["items"] if d["code"] == "MATH")
    request = admin.post("/api/transfers/transfer_requests", {
        "employee_id": employee, "transfer_type": "Interdepartmental", "new_department_id": maths["id"],
        "reason": "Administrative", "effective_date": str(date.today())})
    path = f"/api/transfers/transfer_requests/{request['id']}"
    admin.post(f"{path}/submit")
    approve(users, path, "hod", "hr", "registrar")
    assert admin.get(f"/api/employees/employees/{employee}")["department_id"] == maths["id"]


def test_recruitment_to_probation(users):
    admin, hr = users["admin"], users["hr"]
    vacancy = first(hr, "/api/recruitment/vacancies")
    person = hr.post("/api/persons/persons", {"first_name": "Asha", "last_name": "Pillai"})
    candidate = hr.post("/api/recruitment/recruitment_candidates", {"person_id": person["id"], "candidate_number": "CAN-1"})
    application = hr.post("/api/recruitment/job_applications", {"vacancy_id": vacancy["id"], "candidate_id": candidate["id"], "application_number": "APP-1"})
    hr.post("/api/recruitment/interview_records", {"application_id": application["id"], "scheduled_at": "2026-01-10T10:00:00", "score": 82})
    assert hr.post(f"/api/recruitment/vacancies/{vacancy['id']}/merit-list")[0]["rank"] == 1
    order = hr.post("/api/appointments/appointment_orders", {
        "application_id": application["id"], "order_number": "ORD-1", "employment_category": "Probationary",
        "issued_at": str(date.today()), "designation_id": vacancy["designation_id"], "department_id": vacancy["department_id"],
        "probation_months": 12, "initial_basic": 60000})
    path = f"/api/appointments/appointment_orders/{order['id']}"
    join = {"employee_number": "EMP200", "joining_date": str(date.today())}
    hr.post(f"{path}/join", join, expect=409)
    hr.post(f"{path}/submit")
    approve(users, path, "hr", "registrar")
    employee = hr.post(f"{path}/join", join)["employee_id"]
    hr.post(f"{path}/join", join, expect=409)
    probation = first(admin, f"/api/appointments/probation_records?employee_id={employee}")
    path = f"/api/appointments/probation_records/{probation['id']}"
    admin.post(f"{path}/submit")
    approve(users, path, "admin", "hr", "registrar")
    record = admin.get(f"/api/employees/employees/{employee}")
    assert (record["employment_status"], record["employment_category"]) == ("active", "Permanent")


def test_retirement(users):
    hr, admin = users["hr"], users["admin"]
    hr.post("/api/retirement/refresh")
    listing = hr.get("/api/employees/employees?q=EMP012")["items"]
    employee = listing[0]["id"]
    assert hr.get(f"/api/retirement/settlement/{employee}")
    case = hr.post("/api/retirement/retirement_cases", {"employee_id": employee, "case_number": "RC-1",
                                                        "retirement_type": "Superannuation", "retirement_date": str(date.today())})
    path = f"/api/retirement/retirement_cases/{case['id']}"
    hr.post(f"{path}/submit")
    approve_first = hr.post(f"{path}/approve", {"remarks": "ok"})
    assert approve_first["status"] == "pending"
    users["finance"].post(f"{path}/approve", {"remarks": "ok"})
    users["vc"].post(f"{path}/approve", {"remarks": "ok"}, expect=409)  # checks and clearances outstanding
    checks = ("dob appointment service_history leave salary pension gratuity dues").split()
    hr.patch(path, {f"{name}_verified": True for name in checks})
    for item in hr.get(f"/api/retirement/retirement_clearances?retirement_case_id={case['id']}")["items"]:
        hr.patch(f"/api/retirement/retirement_clearances/{item['id']}", {"status": "cleared"})
    users["vc"].post(f"{path}/approve", {"remarks": "ok"})
    record = admin.get(f"/api/employees/employees/{employee}")
    assert (record["employment_status"], record["is_active"]) == ("retired", False)
    assert admin.get(f"/api/pension/pension_records?employee_id={employee}")["total"] == 1
    assert admin.get(f"/api/retirement/final_settlements?employee_id={employee}")["total"] == 1


def test_grievance_and_profile_correction(users):
    staff, hr = users["staff"], users["hr"]
    mine = staff.me["employee_id"]
    staff.post("/api/grievances/employee_grievances", {"employee_id": mine, "description": "Pay query", "category": "Salary"})
    assert staff.get("/api/grievances/employee_grievances")["total"] == 1
    request = staff.post("/api/persons/profile_correction_requests", {
        "employee_id": mine, "field_name": "phone", "requested_value": "9000000001", "reason": "Changed"})
    path = f"/api/persons/profile_correction_requests/{request['id']}"
    staff.post(f"{path}/submit")
    approve(users, path, "hr")
    assert staff.get(f"/api/employees/{mine}/profile")["person"]["phone"] == "9000000001"
