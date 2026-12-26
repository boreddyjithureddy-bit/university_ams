"""Document uploads and downloads, always through the owning record's permissions."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import Principal, get_principal
from app.core.security import now
from app.db.session import get_db
from app.services import documents, records
from app.services.common import insert, row, update
from app.services.registry import RESOURCES
from app.utils.audit import audit

router = APIRouter(prefix="/api/files", tags=["Documents"])

# record type -> file column
ATTACHMENTS = {
    "persons": "photograph_key", "person_documents": "storage_key", "employee_qualifications": "certificate_key",
    "employee_experience": "experience_certificate_key", "employee_joinings": "joining_report_key",
    "employee_duty_assignments": "evidence_key", "leave_applications": "document_key",
    "employee_disciplinary_records": "supporting_document_key", "employee_training": "certificate_key",
    "professional_development": "evidence_key",
}


def _target(name: str):
    if name not in ATTACHMENTS:
        raise HTTPException(404, "This record type has no attachment")
    return RESOURCES[name], ATTACHMENTS[name]


@router.post("/registry", status_code=201)
def upload_document(document_type: str = Form(...), file: UploadFile = File(...), employee_id: int | None = Form(None),
                    category_id: int | None = Form(None), principal: Principal = Depends(get_principal),
                    db: Session = Depends(get_db)):
    """Appointment orders, signed agreements, identity and address proofs, and other documents."""
    scope = principal.require("documents.create")
    if scope == "self":
        employee_id = principal.employee_id
    elif employee_id:
        records.get_record(db, principal, RESOURCES["employees"], employee_id)
    person_id = row(db, "employees", employee_id)["person_id"] if employee_id else None
    key, original, digest = documents.store(file)
    record_id = insert(db, "document_registry", category_id=category_id, employee_id=employee_id, person_id=person_id,
                       document_type=document_type[:100], storage_key=key, original_filename=original, sha256=digest,
                       uploaded_by_user_id=principal.id, uploaded_at=now())
    audit(db, principal, "upload", "document_registry", record_id)
    db.commit()
    return {"id": record_id}


@router.get("/registry/{record_id}")
def download_document(record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    principal.require("documents.download")
    record = records.get_record(db, principal, RESOURCES["document_registry"], record_id)
    audit(db, principal, "download", "document_registry", record_id)
    db.commit()
    return FileResponse(documents.path_for(record["storage_key"]), filename=record["original_filename"])


@router.post("/{name}/{record_id}")
def attach(name: str, record_id: int, file: UploadFile = File(...), principal: Principal = Depends(get_principal),
           db: Session = Depends(get_db)):
    resource, column = _target(name)
    permission = "update" if principal.can(f"{resource.module}.update") else "create"
    record = records.get_record(db, principal, resource, record_id, permission)
    if principal.scope(f"{resource.module}.{permission}") == "self":
        own_person = principal.employee and record.get("person_id", record_id if name == "persons" else None) == principal.employee.person_id
        if record.get("employee_id") != principal.employee_id and not own_person:
            raise HTTPException(403, "You can only attach files to your own records")
        if record.get("verification_status") == "verified":
            raise HTTPException(409, "Verified records cannot be changed")
    key, original, _ = documents.store(file)
    values = {column: key}
    if "original_filename" in resource.table.c:
        values["original_filename"] = original
    update(db, name, record_id, **values)
    audit(db, principal, "upload", name, record_id)
    db.commit()
    return {"id": record_id, "filename": original}


@router.get("/{name}/{record_id}")
def fetch(name: str, record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    resource, column = _target(name)
    record = records.get_record(db, principal, resource, record_id)
    if not record[column]:
        raise HTTPException(404, "No file attached")
    audit(db, principal, "download", name, record_id)
    db.commit()
    return FileResponse(documents.path_for(record[column]), filename=record.get("original_filename") or record[column])
