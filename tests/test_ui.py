"""UI의 사용자 동작과 팀원 모듈 연결을 검증합니다."""

import sys
from io import BytesIO
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from file_handler import make_txt_bytes, read_txt_file
from detector import find_personal_info


@pytest.fixture
def backend(monkeypatch):
    calls = {}
    detector = ModuleType("detector")
    masker = ModuleType("masker")

    def detect(text, kinds):
        calls["selected_types"] = kinds
        if "phone" in kinds and "010-1234-5678" in text:
            start = text.index("010-1234-5678")
            return [SimpleNamespace(kind="phone", start=start, end=start + 13)]
        return []

    def mask(text, detections, mode):
        calls["mode"] = mode
        for item in reversed(detections):
            replacement = "[전화번호 가림]" if mode == "full" else "010-****-5678"
            text = text[:item.start] + replacement + text[item.end:]
        return text

    detector.find_personal_info = detect
    masker.mask_personal_info = mask
    monkeypatch.setitem(sys.modules, "detector", detector)
    monkeypatch.setitem(sys.modules, "masker", masker)
    return calls


def app():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
    assert not at.exception
    return at


def test_without_backend_shows_explicit_demo_only(monkeypatch):
    monkeypatch.setitem(sys.modules, "detector", None)
    monkeypatch.setitem(sys.modules, "masker", None)
    at = app()
    assert at.button(key="submit").disabled
    at.button(key="example").click().run()
    assert not at.exception
    assert "실제 탐지" in at.warning[0].value
    assert "[이메일 가림]" in at.text_area[1].value
    assert not at.get("download_button")


def test_processes_text_and_invalidates_stale_results(backend):
    at = app()
    at.text_area[0].input("연락처: 010-1234-5678").run()
    at.button(key="submit").click().run()
    assert not at.exception
    assert at.text_area[1].value == "연락처: [전화번호 가림]"
    assert at.metric[0].value == "1건"
    assert len(at.get("download_button")) == 1
    at.text_area[0].input("새로운 내용").run()
    assert len(at.text_area) == 1
    assert not at.get("download_button")


def test_options_reach_backend_and_reset_clears_input(backend):
    at = app()
    at.text_area[0].input("010-1234-5678").run()
    at.checkbox[1].uncheck().run()
    at.radio(key="mask_mode").set_value("부분 가림").run()
    at.button(key="submit").click().run()
    assert not at.exception
    assert backend == {"selected_types": ["phone"], "mode": "partial"}
    assert at.text_area[1].value == "010-****-5678"
    at.button(key="reset").click().run()
    assert at.text_area[0].value == ""
    assert not at.get("download_button")


def test_empty_input_and_no_selected_types(backend):
    at = app()
    at.button(key="submit").click().run()
    assert "입력" in at.warning[0].value
    at.text_area[0].input("안녕하세요").run()
    at.checkbox[0].uncheck().run()
    at.checkbox[1].uncheck().run()
    at.button(key="submit").click().run()
    assert "하나 이상" in at.warning[0].value
    assert backend == {}


def test_backend_failure_does_not_expose_input(backend, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("민감한 원문 및 내부 오류")

    monkeypatch.setattr(sys.modules["masker"], "mask_personal_info", fail)
    at = app()
    at.text_area[0].input("010-1234-5678").run()
    at.button(key="submit").click().run()
    assert not at.exception
    assert "오류" in at.error[0].value
    assert "민감한 원문" not in at.error[0].value
    assert not at.get("download_button")


def test_zero_matches_and_settings_change(backend):
    at = app()
    at.text_area[0].input("일반 문장입니다.").run()
    at.button(key="submit").click().run()
    assert not at.exception
    assert at.text_area[1].value == "일반 문장입니다."
    assert at.metric[0].value == "0건"
    at.checkbox[0].uncheck().run()
    assert not at.get("download_button")


def test_file_encodings_and_download_roundtrip():
    text = "연락처: [전화번호 가림]\n한글 텍스트"
    for encoding in ("utf-8", "utf-8-sig", "cp949", "euc-kr"):
        assert read_txt_file(BytesIO(text.encode(encoding))) == text
    assert make_txt_bytes(text).startswith(b"\xef\xbb\xbf")
    assert read_txt_file(BytesIO(make_txt_bytes(text))) == text


def test_real_detector_connects_to_ui(monkeypatch):
    masker = ModuleType("masker")

    def mask(text, detections, mode):
        for finding in reversed(detections):
            text = text[:finding.start] + "[가림]" + text[finding.end:]
        return text

    masker.mask_personal_info = mask
    monkeypatch.setitem(sys.modules, "masker", masker)
    at = app()
    at.text_area[0].input("010-1234-5678 / sample@example.com").run()
    at.button(key="submit").click().run()
    assert not at.exception
    assert at.metric[0].value == "2건"
    assert at.text_area[1].value == "[가림] / [가림]"
    at.checkbox(key="phone").uncheck().run()
    at.button(key="submit").click().run()
    assert at.metric[0].value == "1건"
    assert at.text_area[1].value == "010-1234-5678 / [가림]"
