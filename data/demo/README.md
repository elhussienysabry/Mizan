# Demonstration data

These files are **synthetic Northstar Commerce demonstration data**. They are
not production data, not customer data, and not the approved `OQ-005` dataset.

The `northstar-week` batch is a small, deterministic input set for the Phase
8.20 demo. It includes:

- a confirmed order-to-payment-to-settlement chain
- an unpaid order
- two payments that share one order reference
- an order/payment amount difference
- a cancelled order
- one invalid order amount
- a payment whose merchant-order reference is unavailable
- an extra settlement line
- a bank credit for the settlement payout

Bank transactions are ingested for source completeness. Matching Gateway
Settlements to Bank Transactions remains deferred.

See [`docs/demo/README.md`](../../docs/demo/README.md) for startup, reset, and
the walkthrough. The rendered film is
[`demo/video/mizan-demo.mp4`](../../demo/video/mizan-demo.mp4).
