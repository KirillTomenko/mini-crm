from fastapi import APIRouter, HTTPException, Request
from ..schemas import ClientCreate, ClientUpdate

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("")
def list_clients(request: Request, status: str | None = None, search: str | None = None):
    return request.app.state.crm.list_clients(status=status, search=search)


@router.post("")
def create_client(payload: ClientCreate, request: Request):
    return request.app.state.crm.create_client(**payload.model_dump())


@router.get("/{client_id}")
def get_client(client_id: int, request: Request):
    client = request.app.state.crm.get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@router.patch("/{client_id}")
def update_client(client_id: int, payload: ClientUpdate, request: Request):
    fields = {k: v for k, v in payload.model_dump().items() if v is not None}
    client = request.app.state.crm.update_client(client_id, **fields)
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@router.post("/{client_id}/archive")
def archive_client(client_id: int, request: Request):
    client = request.app.state.crm.archive_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@router.delete("/{client_id}")
def delete_client(client_id: int, request: Request):
    if not request.app.state.crm.delete_client(client_id):
        raise HTTPException(404, "Client not found")
    return {"deleted": True}
