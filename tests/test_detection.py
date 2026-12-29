import random

from backend.integrations.sigma_engine import SigmaRule
from backend.modules.counterintel.detection import AlertType, detect_anomalies
from backend.seed_data import _generate_ci_logs, analyse_ci_logs

PEOPLE = {"u1": {"clearance": "Secret"}}
ASSETS = {"a1": {"path": "/plans", "required_clearance": "Top Secret"}, "a2": {"path": "/memo", "required_clearance": "Secret"}}


def run(*events):
    return {a.alert_type for a in detect_anomalies(list(events), PEOPLE, ASSETS, {"u1": {"a2"}})}


def event(time, kind="file_access", **extra):
    return {"timestamp": f"2026-01-05T{time}+00:00", "user_id": "u1", "event_type": kind, "status": "success", **extra}


def test_normal_work_raises_nothing():
    assert run(event("09:00:00", "login"), event("09:05:00", asset_id="a2")) == set()


def test_reading_above_clearance():
    assert run(event("10:00:00", asset_id="a1")) == {AlertType.CLEARANCE_VIOLATION, AlertType.UNAPPROVED_ACCESS}


def test_five_failed_logins_in_an_hour():
    tries = [event(f"10:0{i}:00", "login", status="failed") for i in range(5)]
    assert run(*tries[:4]) == set()
    assert run(*tries) == {AlertType.FAILED_LOGINS}


def test_copy_soon_after_usb_insert():
    usb, copy = event("10:00:00", "usb_insert"), event("10:05:00", asset_id="a2", bytes_out=10)
    assert run(usb, copy) == {AlertType.USB_EXFILTRATION}
    assert run(usb, event("11:05:00", asset_id="a2", bytes_out=10)) == set()


def test_sample_logs_flag_only_the_planted_people():
    random.seed(1)
    alerts, scores = analyse_ci_logs(_generate_ci_logs())
    assert {a["user_id"] for a in alerts} == {"u004", "u007", "u008"}
    assert scores["u001"] == 0 and scores["u007"] > scores["u008"] > 0


def test_sigma_and_not_condition():
    rule = SigmaRule({"detection": {"selection": {"summary": "login"}, "filter": {"summary": "test"}, "condition": "selection and not filter"}})
    assert rule.matches({"summary": "failed login"})
    assert not rule.matches({"summary": "failed login test"})
