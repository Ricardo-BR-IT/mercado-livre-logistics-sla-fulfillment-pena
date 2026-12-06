import pytest
from handler import execute_action, handle_webhook

def test_audit_fulfillment_penalties_invariants():
    """Test primary action with standard payload and verify numeric precision."""
    payload = {
        "seller_id": "ML-99827341",
        "date_range_start": "2023-10-01",
        "date_range_end": "2023-10-31",
        "currency": "BRL",
        "threshold_variance_pct": 0.02,
        "include_shipping_labels": True
    }
    ctx = {"access_token": "valid_token"}
    result = execute_action("audit_fulfillment_penalties", payload, ctx)
    
    assert result["status"] == "success"
    assert result["seller_id"] == "ML-99827341"
    assert result["authenticated"] is True
    assert result["summary"]["total_shipments"] == 3
    # SHIP-002: 20.00 -> 25.00 (25% variance > 2% threshold)
    assert result["summary"]["flagged_count"] == 1
    assert result["summary"]["total_delta"] == 5.10

def test_secondary_actions_and_edge_cases():
    """Test remaining valid actions with edge-case values."""
    ctx = {"access_token": "token"}
    
    # Test reconcile_shipping_deductions
    res1 = execute_action("reconcile_shipping_deductions", {"seller_id": "S-001"}, ctx)
    assert res1["status"] == "success"
    
    # Test generate_sla_compliance_report
    res2 = execute_action("generate_sla_compliance_report", {"seller_id": "S-002"}, ctx)
    assert res2["status"] == "success"
    
    # Test unsupported action
    res3 = execute_action("invalid_action", {}, ctx)
    assert res3["status"] == "error"
    assert "Unsupported action" in res3["message"]

def test_handle_webhook_sla_breach():
    """Test webhook handling for logistics.sla_breach event."""
    payload = {"seller_id": "SELLER-123", "breach_id": "B-999"}
    ctx = {"access_token": "secret"}
    
    result = handle_webhook("logistics.sla_breach", payload, ctx)
    
    assert result["handled"] is True
    assert result["event_type"] == "logistics.sla_breach"
    assert result["audit_result"]["status"] == "success"
    assert result["audit_result"]["seller_id"] == "SELLER-123"

def test_resilience_and_invalid_inputs():
    """Test boundary conditions and invalid input handling."""
    ctx = {}
    
    # Test non-dict payload
    with pytest.raises(ValueError, match="Payload must be a dictionary"):
        execute_action("audit_fulfillment_penalties", "invalid_payload", ctx)
        
    # Test ignored event type
    ignored = handle_webhook("unknown.event", {}, ctx)
    assert ignored["handled"] is False
    assert ignored["status"] == "ignored"
    
    # Test missing auth context
    res = execute_action("audit_fulfillment_penalties", {"seller_id": "A"}, {})
    assert res["authenticated"] is False
    
    # Test high threshold (should result in 0 flagged)
    res_high_threshold = execute_action("audit_fulfillment_penalties", {
        "threshold_variance_pct": 1.0
    }, ctx)
    assert res_high_threshold["summary"]["flagged_count"] == 0

def test_numeric_precision_boundary():
    """Verify that _calculate_penalty_delta handles zero expected values."""
    from handler import _calculate_penalty_delta
    # Test division by zero safety in internal helper
    result = _calculate_penalty_delta(0, 10.0, 0.05)
    assert result["variance_pct"] == 0.0
    assert result["is_flagged"] is False