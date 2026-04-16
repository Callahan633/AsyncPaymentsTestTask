from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from src.application.dto import CreatePaymentCommand
from src.application.use_cases.create_payment import CreatePaymentUseCase, GetPaymentUseCase
from src.domain.payment.entity import Payment
from src.domain.payment.exceptions import DomainError
from src.presentation.api.auth import require_api_key
from src.presentation.api.deps import get_create_payment_use_case, get_get_payment_use_case
from src.presentation.api.schemas import (
    CreatePaymentRequest,
    CreatePaymentResponse,
    PaymentResponse,
)

router = APIRouter(prefix="/api/v1/payments", tags=["payments"], dependencies=[Depends(require_api_key)])


def _to_response(p: Payment) -> PaymentResponse:
    return PaymentResponse(
        payment_id=p.id,
        amount=p.money.amount,
        currency=p.money.currency.value,
        description=p.description,
        metadata=p.metadata,
        status=p.status.value,
        webhook_url=p.webhook_url,
        created_at=p.created_at,
        processed_at=p.processed_at,
    )


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=CreatePaymentResponse)
async def create_payment(
    body: CreatePaymentRequest,
    response: Response,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    use_case: CreatePaymentUseCase = Depends(get_create_payment_use_case),
) -> CreatePaymentResponse:
    try:
        payment = await use_case.execute(
            CreatePaymentCommand(
                amount=body.amount,
                currency=body.currency,
                description=body.description,
                metadata=body.metadata,
                webhook_url=str(body.webhook_url),
                idempotency_key=idempotency_key,
            )
        )
    except DomainError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    response.status_code = status.HTTP_202_ACCEPTED
    return CreatePaymentResponse(
        payment_id=payment.id, status=payment.status.value, created_at=payment.created_at
    )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    use_case: GetPaymentUseCase = Depends(get_get_payment_use_case),
) -> PaymentResponse:
    payment = await use_case.execute(payment_id)
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return _to_response(payment)
