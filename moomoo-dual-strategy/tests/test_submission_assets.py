import importlib.util
from datetime import datetime, timezone
from pathlib import Path


def load_module():
    path = Path(__file__).resolve().parents[1] / "reports/competition/refresh_submission_assets.py"
    spec = importlib.util.spec_from_file_location("refresh_submission_assets", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_final_broker_point_is_appended_after_last_runner_mark():
    module = load_module()
    last = datetime(2026, 11, 27, 15, 51, 17, tzinfo=timezone.utc)
    close = datetime(2026, 11, 27, 18, 0, tzinfo=timezone.utc)

    points = module.append_final_broker_point([(last, 100388.05, 100463.9706)], 100393.238, 100463.9706, close)

    assert points[-1] == (close, 100393.238, 100463.9706)
    assert len(points) == 2


def test_final_broker_point_is_not_appended_before_existing_mark():
    module = load_module()
    later = datetime(2026, 11, 27, 18, 1, tzinfo=timezone.utc)
    close = datetime(2026, 11, 27, 18, 0, tzinfo=timezone.utc)

    points = module.append_final_broker_point([(later, 100393.238, 100463.9706)], 100393.238, 100463.9706, close)

    assert points == [(later, 100393.238, 100463.9706)]
