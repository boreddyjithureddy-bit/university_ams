"""One typed router per module, generated from the resource registry (documented in /docs)."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import Principal, get_principal
from app.db.session import get_db
from app.services import records
from app.services.registry import RESOURCES, Resource
from app.services.validation import input_model
from app.workflows import engine

RESERVED = {"q", "sort", "order", "limit", "offset"}


class Decision(BaseModel):
    remarks: str | None = None


def _register(router: APIRouter, resource: Resource):
    path = f"/{resource.name}"
    Create, Update = input_model(resource, False), input_model(resource, True)

    def list_items(request: Request, q: str | None = Query(None, max_length=100), sort: str | None = None,
                   order: str = Query("desc", pattern="^(asc|desc)$"), limit: int = Query(50, ge=1, le=200),
                   offset: int = Query(0, ge=0), principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        filters = {k: v for k, v in request.query_params.items() if k not in RESERVED and v != ""}
        return records.list_records(db, principal, resource, q=q, filters=filters, sort=sort,
                                    descending=order == "desc", limit=limit, offset=offset)

    def get_item(record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        return records.serialize(db, resource.table, [records.get_record(db, principal, resource, record_id)])[0]

    def create_item(payload: Create, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        return records.create_record(db, principal, resource, payload.model_dump(exclude_unset=True))

    def update_item(record_id: int, payload: Update, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        return records.update_record(db, principal, resource, record_id, payload.model_dump(exclude_unset=True))

    def delete_item(record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        records.delete_record(db, principal, resource, record_id)

    add = router.add_api_route
    add(path, list_items, methods=["GET"], name=f"list_{resource.name}", summary=f"List {resource.label}")
    add(path + "/{record_id}", get_item, methods=["GET"], name=f"get_{resource.name}", summary=f"Read {resource.label}")
    if not resource.readonly:
        add(path, create_item, methods=["POST"], status_code=201, name=f"create_{resource.name}", summary=f"Create {resource.label}")
        add(path + "/{record_id}", update_item, methods=["PATCH"], name=f"update_{resource.name}", summary=f"Update {resource.label}")
    if resource.deletable:
        add(path + "/{record_id}", delete_item, methods=["DELETE"], status_code=204, response_class=Response,
            name=f"delete_{resource.name}", summary=f"Delete {resource.label}")
    if resource.workflow:
        _register_workflow(router, resource)


def _register_workflow(router: APIRouter, resource: Resource):
    name, path = resource.workflow, f"/{resource.name}/{{record_id}}"

    def approvals(record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        # Approvers may review records awaiting them even without general read access.
        state = engine.describe(db, principal, name, record_id)
        if not state["can_decide"]:
            records.get_record(db, principal, resource, record_id)
        return state

    def submit(record_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        self_submittable = resource.self_create or resource.name == "employee_appraisals"
        permission = "create" if principal.can(f"{resource.module}.create") else "read"
        record = records.get_record(db, principal, resource, record_id, permission)
        own = self_submittable and record.get("employee_id") == principal.employee_id
        if not own and principal.scope(f"{resource.module}.create") in (None, "self"):
            raise HTTPException(403, "You cannot submit this record")
        result = engine.submit(db, principal, name, record_id)
        db.commit()
        return result

    def approve(record_id: int, payload: Decision, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        result = engine.decide(db, principal, name, record_id, True, payload.remarks)
        db.commit()
        return result

    def reject(record_id: int, payload: Decision, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
        result = engine.decide(db, principal, name, record_id, False, payload.remarks)
        db.commit()
        return result

    router.add_api_route(path + "/approvals", approvals, methods=["GET"], name=f"approvals_{resource.name}")
    router.add_api_route(path + "/submit", submit, methods=["POST"], name=f"submit_{resource.name}")
    router.add_api_route(path + "/approve", approve, methods=["POST"], name=f"approve_{resource.name}")
    router.add_api_route(path + "/reject", reject, methods=["POST"], name=f"reject_{resource.name}")


def build_routers() -> list[APIRouter]:
    routers: dict[str, APIRouter] = {}
    for resource in RESOURCES.values():
        router = routers.setdefault(resource.module, APIRouter(prefix=f"/api/{resource.module}", tags=[resource.module.title()]))
        _register(router, resource)
    return list(routers.values())
