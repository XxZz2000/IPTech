from datetime import datetime, timedelta
from decimal import Decimal
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from ip_order_billing import IPBillingManager, OrderStatus


def test_end_to_end_ip_billing_flow():
    manager = IPBillingManager()

    order = manager.create_order(
        client_name="ACME Corp",
        client_email="legal@acme.com",
        matter_name="商标注册-美国",
        service_fee=Decimal("1200"),
        government_fee=Decimal("350"),
        discount=Decimal("50"),
        tax_rate=Decimal("0.06"),
    )

    email_body = manager.generate_client_bill_email(order.order_id, "https://pay.example.com/123")
    assert "应付总额" in email_body
    assert manager.orders[order.order_id].status == OrderStatus.BILLED

    manager.mark_client_paid(order.order_id)
    assert manager.orders[order.order_id].status == OrderStatus.CLIENT_PAID

    invoice = manager.generate_lawyer_invoice(
        order_id=order.order_id,
        lawyer_name="John Attorney",
        lawyer_email="john@firm.com",
        amount=Decimal("900"),
        due_date=datetime.utcnow() + timedelta(days=30),
    )
    assert manager.orders[order.order_id].status == OrderStatus.LAWYER_INVOICED

    manager.pay_lawyer_invoice(invoice.invoice_id)
    assert manager.orders[order.order_id].status == OrderStatus.LAWYER_PAID
    assert manager.lawyer_invoices[invoice.invoice_id].paid is True


def test_invalid_status_transition_for_client_paid():
    manager = IPBillingManager()
    order = manager.create_order(
        client_name="ACME Corp",
        client_email="legal@acme.com",
        matter_name="专利申请",
        service_fee=Decimal("2000"),
    )

    try:
        manager.mark_client_paid(order.order_id)
        assert False, "Expected ValueError"
    except ValueError as err:
        assert "不允许" in str(err)
