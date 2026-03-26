# 知产订单账单管理

本仓库实现了一个可复用的知产订单账单管理模块，覆盖以下流程：

1. 创建知产订单（服务费、官费、折扣、税率）。
2. 生成发给客户的账单邮件正文（用于支付）。
3. 标记客户付款。
4. 生成律师 Invoice。
5. 向律师支付费用并更新订单状态。

## 快速使用

```python
from decimal import Decimal
from datetime import datetime, timedelta
from ip_order_billing import IPBillingManager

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

email = manager.generate_client_bill_email(order.order_id, "https://pay.example.com/123")
manager.mark_client_paid(order.order_id)

invoice = manager.generate_lawyer_invoice(
    order_id=order.order_id,
    lawyer_name="John Attorney",
    lawyer_email="john@firm.com",
    amount=Decimal("900"),
    due_date=datetime.utcnow() + timedelta(days=30),
)

manager.pay_lawyer_invoice(invoice.invoice_id)
```

## 运行测试

```bash
pytest -q
```
