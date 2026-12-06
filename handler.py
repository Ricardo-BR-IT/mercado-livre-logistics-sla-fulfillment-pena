import json
import hashlib
import hmac
import re
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from typing import Any, Dict

def _validate_cnpj(cnpj: str) -> bool:
    """Validates Brazilian CNPJ using Mod-11 algorithm."""
    val = re.sub(r'\D', '', str(cnpj))
    if len(val) != 14: return False
    def calc(digits: str) -> int:
        weights = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        s = sum(int(d) * w for d, w in zip(digits, weights))
        res = s % 11
        return 0 if res < 2 else 11 - res
    return val[-2:] == f"{calc(val[:12])}{calc(val[:12] + str(calc(val[:12])))}"

def _calculate_penalty_delta(expected: float, actual: float, threshold: float) -> Dict[str, Any]:
    """Calculates variance and flags potential overcharges with high precision."""
    exp, act = Decimal(str(expected)), Decimal(str(actual))
    diff = act - exp
    variance = abs(diff / exp) if exp != 0 else Decimal(0)
    return {
        "delta": float(diff.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "variance_pct": float(variance.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
        "is_flagged": variance > Decimal(str(threshold))
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes core logistics audit logic with strict schema compliance."""
    valid_actions = ["audit_fulfillment_penalties", "reconcile_shipping_deductions", "generate_sla_compliance_report"]
    
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary")
    
    if action not in valid_actions:
        return {"action": action, "status": "error", "message": f"Unsupported action: {action}"}
    
    seller_id = payload.get("seller_id", "UNKNOWN")
    threshold = payload.get("threshold_variance_pct", 0.02)
    
    # Simulated domain data processing
    shipments = [
        {"id": "SHIP-001", "expected": 15.50, "actual": 15.50},
        {"id": "SHIP-002", "expected": 20.00, "actual": 25.00},
        {"id": "SHIP-003", "expected": 12.00, "actual": 12.10}
    ]
    
    results = []
    for s in shipments:
        res = _calculate_penalty_delta(s["expected"], s["actual"], threshold)
        results.append({**s, **res})
    
    return {
        "action": action,
        "status": "success",
        "seller_id": seller_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_shipments": len(results),
            "flagged_count": len([r for r in results if r["is_flagged"]]),
            "total_delta": float(sum(Decimal(str(r["delta"])) for r in results).quantize(Decimal("0.01")))
        },
        "details": results,
        "authenticated": bool(tenant_ctx.get("access_token"))
    }

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes incoming marketplace events."""
    valid_events = ["order.created", "invoice.payment_failed", "logistics.sla_breach"]
    
    if event_type not in valid_events:
        return {"handled": False, "event_type": event_type, "status": "ignored"}
    
    if event_type == "logistics.sla_breach":
        audit_result = execute_action("audit_fulfillment_penalties", {
            "seller_id": payload.get("seller_id", "N/A"),
            "threshold_variance_pct": 0.05
        }, tenant_ctx)
        return {"handled": True, "event_type": event_type, "audit_result": audit_result}
    
    return {"handled": True, "event_type": event_type, "status": "processed"}

def verify_signature(payload_str: str, secret: str, signature: str) -> bool:
    """Verifies HMAC-SHA256 signature for secure webhook delivery."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)