"""개인정보 탐지 모듈 (담당: 1번)

텍스트에서 전화번호와 이메일을 찾아 종류, 원문, 위치를 돌려준다.
가림 처리(2번), 사용자 화면(3번), 파일 처리(4번)는 이 모듈의 결과를 받아서 쓴다.

사용 예:
    from detector import find_personal_info

    for f in find_personal_info("문의: 010-1234-5678, test@example.com"):
        print(f.kind, f.value, f.start, f.end)
    # phone 010-1234-5678 4 17
    # email test@example.com 19 35
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Iterable

PHONE = "phone"
EMAIL = "email"
KINDS = (PHONE, EMAIL)

# 전화번호
#   휴대폰   010-1234-5678, 010 1234 5678, 010.1234.5678, 01012345678
#   국가번호 +82 10-1234-5678, +82-2-123-4567
#   지역번호 02-123-4567, (02) 123-4567, 031-1234-5678
#   인터넷   070-1234-5678
#   (1588-1234 같은 대표번호는 "1850-1900" 같은 연도 범위와 구분이 안 돼서 제외)
_PHONE_RE = re.compile(
    r"""
    (?<![\d+])                         # 앞에 숫자가 붙어 있으면 전화번호가 아님
    (?:
        \+82[-.\s]?(?:\(0\)|0)?(?:1[016789]|2|[3-6][1-5]|70)  # 국가번호 +82, 뒤의 0은 있어도 됨
      | \(0(?:1[016789]|2|[3-6][1-5]|70)\)                    # 괄호로 감싼 지역번호 (02)
      | 0(?:1[016789]|2|[3-6][1-5]|70)                        # 휴대폰 / 서울 / 지역번호 / 인터넷전화
    )
    [-.\s]?
    \d{3,4}
    [-.\s]?
    \d{4}
    (?!\d)                             # 뒤에 숫자가 붙어 있어도 아님
    """,
    re.VERBOSE,
)

# 이메일
#   \w는 한글까지 포함하므로 "abc@naver.com으로"처럼 한글이 붙은 경우를 위해 영문/숫자만 허용한다.
_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
    r"(?![A-Za-z0-9-])"
)

_PATTERNS = {PHONE: _PHONE_RE, EMAIL: _EMAIL_RE}


@dataclass(frozen=True)
class Finding:
    """찾은 개인정보 하나.

    kind:   종류 ("phone" 또는 "email")
    value:  원문 그대로의 문자열
    start:  text에서 시작 위치 (0부터, 포함)
    end:    text에서 끝 위치 (포함하지 않음) → text[start:end] == value
    line:   몇 번째 줄인지 (1부터)
    column: 그 줄에서 몇 번째 글자인지 (1부터)
    """

    kind: str
    value: str
    start: int
    end: int
    line: int
    column: int

    def to_dict(self) -> dict:
        return asdict(self)


def _line_col(text: str, index: int) -> tuple[int, int]:
    line = text.count("\n", 0, index) + 1
    line_start = text.rfind("\n", 0, index) + 1
    return line, index - line_start + 1


def find_personal_info(text: str, kinds: Iterable[str] = KINDS) -> list[Finding]:
    """text에서 개인정보를 찾아 앞에서부터 순서대로 돌려준다.

    kinds로 찾을 종류를 고를 수 있다. 예: kinds=["email"]
    """
    if not isinstance(text, str):
        raise TypeError(f"text는 문자열이어야 합니다: {type(text).__name__}")
    kinds = tuple(kinds)
    unknown = [k for k in kinds if k not in _PATTERNS]
    if unknown:
        raise ValueError(f"알 수 없는 종류: {unknown} (가능: {list(KINDS)})")

    matches = [(kind, m) for kind in kinds for m in _PATTERNS[kind].finditer(text)]
    # 긴 것부터 자리를 차지하게 해서 겹치는 결과를 없앤다
    matches.sort(key=lambda km: (-(km[1].end() - km[1].start()), km[1].start()))

    taken: list[tuple[int, int]] = []
    findings: list[Finding] = []
    for kind, m in matches:
        s, e = m.span()
        if any(s < te and ts < e for ts, te in taken):
            continue
        taken.append((s, e))
        line, col = _line_col(text, s)
        findings.append(Finding(kind, m.group(), s, e, line, col))
    return sorted(findings, key=lambda f: f.start)


def count_by_kind(findings: Iterable[Finding]) -> dict[str, int]:
    """종류별 개수. 예: {"phone": 2, "email": 1}"""
    counts = {k: 0 for k in KINDS}
    for f in findings:
        counts[f.kind] = counts.get(f.kind, 0) + 1
    return counts


if __name__ == "__main__":
    import sys

    sample = " ".join(sys.argv[1:]) or "홍길동 010-1234-5678 / hong@example.com 으로 연락 주세요."
    print(f"입력: {sample}")
    results = find_personal_info(sample)
    for f in results:
        print(f"  [{f.kind}] {f.value!r}  위치 {f.start}~{f.end} ({f.line}줄 {f.column}번째 글자)")
    print(f"합계: {count_by_kind(results)}")
