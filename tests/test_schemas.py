import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest
from app.schemas.customers import CustomerCreate
from app.schemas.policies import PolicyCreate


def test_customer_create_validates_national_id():
    customer = CustomerCreate(
        national_id="12345678901234",
        name="أحمد محمد",
        phone="01000000001",
        city="Cairo",
    )
    assert customer.national_id == "12345678901234"

    with pytest.raises(ValidationError):
        CustomerCreate(national_id="123", name="أحمد", city="Cairo")

    with pytest.raises(ValidationError):
        CustomerCreate(national_id="1234567890123a", name="أحمد", city="Cairo")


def test_policy_create_validates_date_order():
    with pytest.raises(ValidationError):
        PolicyCreate(
            national_id="12345678901234",
            package_id=1,
            start_date="2026-01-10",
            end_date="2026-01-10",
        )


def test_chat_request_session_id_optional():
    request = ChatRequest(message="مرحبا")
    assert request.session_id is None
