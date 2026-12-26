# Initial administrator guide

1. Configure `.env` with a MySQL 8 URL, a unique secret key, and bootstrap administrator credentials.
2. Run `alembic upgrade head`, then `python -m app.seed`.
3. Start `uvicorn app.main:app --reload` and sign in at `/`.
4. Create organizational units using `/api/organizations/units` or the interactive Swagger UI. Create `campus` and `department` units before employee records that reference them.
5. Add professional records from the Professional Profile page or the `/api/employees/{id}/professional/...` endpoints. Qualifications are created with `pending` verification status; this phase does not include verification approval.
6. Create a recruitment notice in draft, publish it, create vacancies linked to valid department/designation records, and open the vacancy during the notice window. Applications require `recruitment.apply`.
7. Grant only the needed permissions through the database/RBAC administration process; rerunning the seed command adds newly introduced permissions to the system administrator role.

Employee archive is non-destructive. Do not enter sensitive identifiers or upload identity documents until a university-approved encryption, authorization, retention, and audit policy is deployed.
