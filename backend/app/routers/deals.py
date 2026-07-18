from fastapi import APIRouter, HTTPException, Request
from ..schemas import DealCreate, DealUpdate

router = APIRouter(prefix="/api/deals", tags=["deals"])


@router.get("")
def list_deals(request: Request, client_id: int | None = None, status: str | None = None,
               search: str | None = None):
    return request.app.state.crm.list_deals(client_id=client_id, status=status, search=search)


@router.post("")
def create_deal(payload: DealCreate, request: Request):
    return request.app.state.crm.create_deal(**payload.model_dump())


@router.get("/{deal_id}")
def get_deal(deal_id: int, request: Request):
    deal = request.app.state.crm.get_deal(deal_id)
    if not deal:
        raise HTTPException(404, "Deal not found")
    return deal


@router.patch("/{deal_id}")
def update_deal(deal_id: int, payload: DealUpdate, request: Request):
    fields = {k: v for k, v in payload.model_dump().items() if v is not None}
    deal = request.app.state.crm.update_deal(deal_id, **fields)
    if not deal:
        raise HTTPException(404, "Deal not found")
    return deal


@router.delete("/{deal_id}")
def delete_deal(deal_id: int, request: Request):
    if not request.app.state.crm.delete_deal(deal_id):
        raise HTTPException(404, "Deal not found")
    return {"deleted": True}
