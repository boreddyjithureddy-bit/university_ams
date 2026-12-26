# API documentation

OpenAPI/Swagger UI is generated from FastAPI at `/docs`; the OpenAPI JSON is at `/openapi.json`.

Implemented routes:

| Method | Path | Authorization | Purpose |
|---|---|---|---|
| POST | `/api/auth/token` | Public | Issue a short-lived access token |
| GET | `/api/auth/me` | Authenticated | Current account, roles and permissions |
| GET | `/api/organizations/units` | `organization.read` | Paginated-ready organization-unit listing |
| POST | `/api/organizations/units` | `organization.create` | Create an organization unit |
| GET | `/api/employees` | `employee.read` | Filter and page active employee records |
| POST | `/api/employees` | `employee.create` | Create person and employee in one transaction |
| GET | `/api/employees/{id}` | `employee.read` | Read one employee |
| PATCH | `/api/employees/{id}` | `employee.update` | Update employee and permitted person details |
| POST | `/api/employees/{id}/archive` | `employee.archive` | Archive without destructive deletion |
| GET/POST | `/api/employees/{id}/professional/qualifications` | `professional.read` / `professional.create` | Read/add qualifications; new records start pending verification |
| GET/POST | `/api/employees/{id}/professional/experience` | `professional.read` / `professional.create` | Read/add employment experience |
| GET/POST | `/api/employees/{id}/professional/certifications` | `professional.read` / `professional.create` | Read/add certifications and validity dates |
| GET/POST | `/api/employees/{id}/professional/skills` | `professional.read` / `professional.create` | Read/add employee skills |
| GET/POST | `/api/recruitment/notifications` | `recruitment.read` / `recruitment.create` | List/create notices; new notices are drafts |
| PATCH | `/api/recruitment/notifications/{id}/status` | `recruitment.manage` | Publish, close, or cancel a notice |
| GET/POST | `/api/recruitment/vacancies` | `recruitment.read` / `recruitment.create` | List/create vacancies linked to notices, departments, and designations |
| PATCH | `/api/recruitment/vacancies/{id}/status` | `recruitment.manage` | Open/close/cancel; opening requires a published notice within its date window |
| GET/POST | `/api/recruitment/applications` | `recruitment.read` / `recruitment.apply` | Review/submit applications to open vacancies |

Recruitment applications currently create candidate/person/application records transactionally. Appointment orders, selection committees, interviews, shortlisting, and probation processing are not implemented yet. Other tables remain database architecture only and do not yet have functional API routers.
