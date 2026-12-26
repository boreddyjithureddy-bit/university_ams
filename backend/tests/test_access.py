from datetime import date

from conftest import PASSWORD


def test_requires_sign_in(client):
    for path in ("/api/employees/employees", "/api/dashboard", "/api/reports"):
        assert client.get(path).status_code == 401


def test_pages_and_docs_are_served(client):
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/api/health").json() == {"status": "ok"}


def test_wrong_password_locks_the_account(client, users):
    body = {"email": "nisha.verma@sample.example.edu", "password": "wrong-Password-1"}
    codes = [client.post("/api/auth/token", json=body).status_code for _ in range(6)]
    assert codes[0] == 401
    assert client.post("/api/auth/token", json={**body, "password": PASSWORD}).status_code != 200


def test_employee_sees_only_own_records(users):
    staff = users["staff"]
    mine = staff.me["employee_id"]
    listing = staff.get("/api/employees/employees")
    assert [row["id"] for row in listing["items"]] == [mine]
    other = users["faculty"].me["employee_id"]
    staff.get(f"/api/employees/employees/{other}", expect=404)
    staff.get(f"/api/employees/{other}/profile", expect=404)
    staff.get("/api/reports", expect=403)
    staff.get("/api/admin/users", expect=403)


def test_employee_cannot_change_official_records(users):
    staff = users["staff"]
    mine = staff.me["employee_id"]
    staff.patch(f"/api/employees/employees/{mine}", {"designation": "Registrar"}, expect=403)
    staff.post("/api/salary/employee_salary", {"employee_id": mine, "basic_salary": 999999, "effective_from": "2027-01-01"}, expect=403)
    salary = staff.get("/api/salary/employee_salary")["items"][0]
    staff.patch(f"/api/salary/employee_salary/{salary['id']}", {"basic_salary": 999999}, expect=403)


def test_department_scope(users):
    hod = users["hod"]
    departments = {row["department_id"] for row in hod.get("/api/employees/employees")["items"]}
    assert departments == {hod.get(f"/api/employees/employees/{hod.me['employee_id']}")["department_id"]}


def test_auditor_and_read_only_rules(users):
    users["chancellor"].post("/api/university/departments", {"name": "X", "code": "X"}, expect=403)


def test_registration_creates_a_login(client, users):
    body = {"person": {"first_name": "Kiran", "last_name": "Bose", "date_of_birth": "1992-05-01"},
            "employee": {"employee_number": "EMP100", "designation": "Lecturer", "employment_category": "Permanent",
                         "joining_date": str(date.today())},
            "login_email": "kiran.bose@sample.example.edu", "login_password": "Another-Password-9"}
    created = users["admin"].post("/api/employees/register", body)
    token = client.post("/api/auth/token", json={"email": body["login_email"], "password": body["login_password"]})
    assert token.status_code == 200
    users["admin"].post("/api/employees/register", body, expect=409)
    assert created["id"]


def test_search_sort_and_pagination(users):
    page = users["hr"].get("/api/employees/employees?limit=5&offset=5&sort=employee_number&order=asc")
    assert page["total"] >= 12 and len(page["items"]) == 5 and page["items"][0]["employee_number"] == "EMP006"
    found = users["hr"].get("/api/employees/employees?q=priya")
    assert [row["employee_number"] for row in found["items"]] == ["EMP009"]


def test_reports_in_every_format(users):
    hr = users["hr"]
    reports = hr.get("/api/reports")
    assert len(reports) >= 15
    for item in users["admin"].get("/api/reports"):
        for fmt in ("json", "csv", "xlsx", "pdf"):
            assert users["admin"].get(f"/api/reports/{item['key']}?format={fmt}")


def test_dashboards(users):
    for view in ("chancellor", "vice-chancellor", "registrar", "hr", "finance", "hod"):
        assert users["admin"].get(f"/api/dashboard?view={view}")["cards"]
