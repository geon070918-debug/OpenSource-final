"""개인정보 탐지 모듈 테스트: 다양한 입력 형식을 확인한다.

실행: pytest
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from detector import EMAIL, PHONE, Finding, count_by_kind, find_personal_info  # noqa: E402


def values(text, **kw):
    return [(f.kind, f.value) for f in find_personal_info(text, **kw)]


# ---------- 전화번호: 찾아야 하는 형식 ----------
@pytest.mark.parametrize("phone", [
    "010-1234-5678",      # 하이픈
    "010 1234 5678",      # 공백
    "010.1234.5678",      # 점
    "01012345678",        # 붙여 쓰기
    "011-123-4567",       # 옛 번호 (가운데 3자리)
    "02-123-4567",        # 서울
    "02-1234-5678",
    "(02) 123-4567",      # 괄호
    "031-123-4567",       # 경기
    "064-1234-5678",      # 제주
    "070-1234-5678",      # 인터넷전화
    "+82 10-1234-5678",   # 국가번호
    "+82-10-1234-5678",
    "+82 010-1234-5678",
    "+82-2-123-4567",
])
def test_phone_formats(phone):
    assert values(f"연락처 {phone} 입니다") == [(PHONE, phone)]


@pytest.mark.parametrize("text, phone", [
    ("연락처:010-1234-5678", "010-1234-5678"),        # 앞에 한글/기호가 붙음
    ("010-1234-5678로 연락주세요", "010-1234-5678"),   # 뒤에 한글이 붙음
    ("번호(010-1234-5678)", "010-1234-5678"),          # 괄호 안
    ("tel:01012345678.", "01012345678"),               # 뒤에 마침표
])
def test_phone_with_neighbors(text, phone):
    assert values(text) == [(PHONE, phone)]


# ---------- 전화번호: 찾으면 안 되는 것 ----------
@pytest.mark.parametrize("text", [
    "2024-12-11",                 # 날짜
    "1850-1900년",                # 연도 범위
    "주문번호 1234567890123",      # 긴 숫자
    "010-123-45",                 # 자릿수 부족
    "123010-1234-56789",          # 더 긴 숫자 속에 들어 있음
    "카드 1234-5678-9012-3456",    # 카드번호
    "가격은 15,000원",
    "",
])
def test_not_phone(text):
    assert values(text, kinds=[PHONE]) == []


# ---------- 이메일 ----------
@pytest.mark.parametrize("email", [
    "test@example.com",
    "hong.gildong@naver.com",
    "user_01@gachon.ac.kr",       # 학교 도메인 (점 여러 개)
    "first.last+tag@sub.domain.co.kr",
    "A.B-C@Example.ORG",          # 대문자
    "kim-2025@my-mail.net",
])
def test_email_formats(email):
    assert values(f"메일: {email} 로 보내 주세요") == [(EMAIL, email)]


@pytest.mark.parametrize("text, email", [
    ("abc@naver.com으로 보내세요", "abc@naver.com"),   # 뒤에 한글이 바로 붙음
    ("메일은abc@naver.com", "abc@naver.com"),          # 앞에 한글이 바로 붙음
    ("<abc@naver.com>", "abc@naver.com"),             # 꺾쇠 안
    ("끝은 abc@naver.com.", "abc@naver.com"),          # 문장 끝 마침표
    ("(abc@naver.com)", "abc@naver.com"),
])
def test_email_with_neighbors(text, email):
    assert values(text) == [(EMAIL, email)]


@pytest.mark.parametrize("text", [
    "abc@", "@naver.com", "abc@naver", "abc@@naver.com", "abc@naver.c", "골뱅이 @ 기호",
])
def test_not_email(text):
    assert values(text, kinds=[EMAIL]) == []


# ---------- 위치 정보 ----------
def test_positions_match_value():
    text = "이름: 홍길동, 전화 010-1234-5678, 메일 hong@example.com"
    for f in find_personal_info(text):
        assert text[f.start:f.end] == f.value


def test_line_and_column():
    text = "첫째 줄\n전화: 010-1111-2222\n메일: a@b.com"
    phone, email = find_personal_info(text)
    assert (phone.line, phone.column) == (2, 5)
    assert (email.line, email.column) == (3, 5)


def test_results_are_sorted_by_position():
    text = "b@b.com 010-1111-2222 a@a.com"
    assert [f.kind for f in find_personal_info(text)] == [EMAIL, PHONE, EMAIL]


def test_multiple_and_count():
    text = "010-1111-2222, 02-333-4444, a@a.com"
    found = find_personal_info(text)
    assert count_by_kind(found) == {PHONE: 2, EMAIL: 1}


def test_digits_inside_email_are_not_phone():
    # 이메일 안의 숫자가 전화번호로 따로 잡히면 안 된다
    assert values("01012345678@naver.com") == [(EMAIL, "01012345678@naver.com")]


def test_to_dict():
    [f] = find_personal_info("a@b.com")
    assert f.to_dict() == {"kind": EMAIL, "value": "a@b.com", "start": 0, "end": 7, "line": 1, "column": 1}
    assert isinstance(f, Finding)


# ---------- 옵션과 오류 ----------
def test_kind_filter():
    text = "010-1111-2222 a@a.com"
    assert values(text, kinds=[EMAIL]) == [(EMAIL, "a@a.com")]
    assert values(text, kinds=[PHONE]) == [(PHONE, "010-1111-2222")]


def test_unknown_kind():
    with pytest.raises(ValueError):
        find_personal_info("abc", kinds=["address"])


def test_non_string_input():
    with pytest.raises(TypeError):
        find_personal_info(None)


def test_text_without_personal_info():
    assert find_personal_info("오픈소스 프로젝트 회의는 금요일입니다.") == []
