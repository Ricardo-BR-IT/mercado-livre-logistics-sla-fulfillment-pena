# Mercado Livre Logistics SLA & Fulfillment Penalty Auditor (APIFY)

Automates the reconciliation of Mercado Livre fulfillment logistics data against actual payout deductions to identify unauthorized shipping penalties and SLA breach overcharges. It calculates the delta between expected and actual net payouts based on official API logistics events.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/apify/mercado-livre-logistics-sla-fulfillment-pena
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/apify/mercado-livre-logistics-sla-fulfillment-pena/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/apify/mercado-livre-logistics-sla-fulfillment-pena`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercado-livre-logistics-sla-fulfillment-pena/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
