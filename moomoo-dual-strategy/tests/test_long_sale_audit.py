import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "moomoo-dual-strategy" / "reports" / "competition" / "audit_long_sales.py"
TRADE_LOG = ROOT / "moomoo-dual-strategy" / "reports" / "competition" / "submission_assets" / "submission_trade_log.csv"


def load_auditor():
    spec = importlib.util.spec_from_file_location("audit_long_sales", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_long_sale_since_rule_activation_nets_profit():
    auditor = load_auditor()

    result = auditor.audit(TRADE_LOG, "2026-11-25")

    assert result["sale_count"] == 6
    assert result["all_profitable"] is True
    assert all(row["net_after_fees"] > 0 for row in result["sales"])
    assert {row["broker_order_id"] for row in result["sales"]} == {
        "3342977", "3342978", "3342979", "3344638", "3344643", "3344670"
    }
