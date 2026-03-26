from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional
import uuid


class OrderStatus(str, Enum):
    DRAFT = "draft"
    BILLED = "billed"
    CLIENT_PAID = "client_paid"
    LAWYER_INVOICED = "lawyer_invoiced"
    LAWYER_PAID = "lawyer_paid"


@dataclass
class IPOrder:
    order_id: str
    client_name: str
    client_email: str
    matter_name: str
    service_fee: Decimal
    government_fee: Decimal = Decimal("0")
    discount: Decimal = Decimal("0")
    tax_rate: Decimal = Decimal("0")
    currency: str = "USD"
    status: OrderStatus = OrderStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def subtotal(self) -> Decimal:
        return self.service_fee + self.government_fee - self.discount

    @property
    def tax_amount(self) -> Decimal:
        return self.subtotal * self.tax_rate

    @property
    def total_amount(self) -> Decimal:
        return self.subtotal + self.tax_amount


@dataclass
class LawyerInvoice:
    invoice_id: str
    order_id: str
    lawyer_name: str
    lawyer_email: str
    amount: Decimal
    currency: str
    due_date: datetime
    paid: bool = False
    paid_at: Optional[datetime] = None


class IPBillingManager:
    def __init__(self) -> None:
        self.orders: Dict[str, IPOrder] = {}
        self.lawyer_invoices: Dict[str, LawyerInvoice] = {}

    def create_order(
        self,
        client_name: str,
        client_email: str,
        matter_name: str,
        service_fee: Decimal,
        government_fee: Decimal = Decimal("0"),
        discount: Decimal = Decimal("0"),
        tax_rate: Decimal = Decimal("0"),
        currency: str = "USD",
    ) -> IPOrder:
        order_id = f"ORD-{uuid.uuid4().hex[:10].upper()}"
        order = IPOrder(
            order_id=order_id,
            client_name=client_name,
            client_email=client_email,
            matter_name=matter_name,
            service_fee=service_fee,
            government_fee=government_fee,
            discount=discount,
            tax_rate=tax_rate,
            currency=currency,
        )
        self.orders[order_id] = order
        return order

    def generate_client_bill_email(self, order_id: str, payment_link: str) -> str:
        order = self._get_order(order_id)
        order.status = OrderStatus.BILLED

        return (
            f"主题: 知产服务账单 - {order.matter_name}\n"
            f"收件人: {order.client_email}\n\n"
            f"尊敬的 {order.client_name}：\n\n"
            f"您好！以下是您的知产订单账单明细：\n"
            f"- 订单号：{order.order_id}\n"
            f"- 案件：{order.matter_name}\n"
            f"- 服务费：{order.service_fee:.2f} {order.currency}\n"
            f"- 官费：{order.government_fee:.2f} {order.currency}\n"
            f"- 折扣：{order.discount:.2f} {order.currency}\n"
            f"- 税费：{order.tax_amount:.2f} {order.currency}\n"
            f"- 应付总额：{order.total_amount:.2f} {order.currency}\n\n"
            f"请使用以下支付链接完成付款：\n{payment_link}\n\n"
            f"如有任何疑问，请直接回复本邮件。\n"
            "谢谢！"
        )

    def mark_client_paid(self, order_id: str) -> None:
        order = self._get_order(order_id)
        if order.status not in {OrderStatus.BILLED, OrderStatus.LAWYER_INVOICED}:
            raise ValueError(f"订单状态 {order.status} 不允许标记客户付款")
        order.status = OrderStatus.CLIENT_PAID

    def generate_lawyer_invoice(
        self,
        order_id: str,
        lawyer_name: str,
        lawyer_email: str,
        amount: Decimal,
        due_date: datetime,
    ) -> LawyerInvoice:
        order = self._get_order(order_id)
        if order.status not in {OrderStatus.CLIENT_PAID, OrderStatus.BILLED}:
            raise ValueError("客户尚未进入可开律师账单阶段")

        invoice_id = f"INV-{uuid.uuid4().hex[:10].upper()}"
        invoice = LawyerInvoice(
            invoice_id=invoice_id,
            order_id=order_id,
            lawyer_name=lawyer_name,
            lawyer_email=lawyer_email,
            amount=amount,
            currency=order.currency,
            due_date=due_date,
        )
        self.lawyer_invoices[invoice_id] = invoice
        order.status = OrderStatus.LAWYER_INVOICED
        return invoice

    def pay_lawyer_invoice(self, invoice_id: str) -> None:
        invoice = self._get_invoice(invoice_id)
        if invoice.paid:
            raise ValueError("律师账单已经支付")

        invoice.paid = True
        invoice.paid_at = datetime.utcnow()

        order = self._get_order(invoice.order_id)
        order.status = OrderStatus.LAWYER_PAID

    def get_order_timeline(self, order_id: str) -> List[str]:
        order = self._get_order(order_id)
        timeline = [
            f"订单创建: {order.created_at.isoformat()}",
            f"当前状态: {order.status.value}",
        ]

        related_invoices = [inv for inv in self.lawyer_invoices.values() if inv.order_id == order_id]
        for inv in related_invoices:
            timeline.append(
                f"律师账单 {inv.invoice_id}: 金额 {inv.amount:.2f} {inv.currency}, 已支付={inv.paid}"
            )
        return timeline

    def _get_order(self, order_id: str) -> IPOrder:
        if order_id not in self.orders:
            raise KeyError(f"订单不存在: {order_id}")
        return self.orders[order_id]

    def _get_invoice(self, invoice_id: str) -> LawyerInvoice:
        if invoice_id not in self.lawyer_invoices:
            raise KeyError(f"律师账单不存在: {invoice_id}")
        return self.lawyer_invoices[invoice_id]
