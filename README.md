# OpenSource-final

전화번호와 이메일을 찾아 가려주는 개인정보 가림 도구입니다. 텍스트 직접 입력과 TXT 파일 업로드를 지원하는 Python + Streamlit 프로젝트입니다.

## 현재 구현 상태

- **팀원 3 / 사용자 화면:** 입력 화면, 항목·가림 방식 선택, 실행 버튼, 원본·결과 비교, 탐지 건수, 오류·빈 입력 안내, 초기화 구현.
- **파일 처리:** 기존 `file_handler.py`의 `read_txt_file()`과 `make_txt_bytes()`를 사용합니다.
- **팀원 1 / 탐지:** 기존 `detector.py`의 `find_personal_info(text, kinds=...)` 및 `Finding` 반환 형식과 연결했습니다.
- **팀원 2 / 가림:** `masker.py`를 아래 규약에 맞춰 연결해야 실제 입력을 처리할 수 있습니다. 파일명이나 함수가 다르면 `ui_backend.py`에서 연결부만 수정하세요.
- 모듈이 없을 때는 실제 처리 버튼이 비활성화됩니다. **‘예시 결과 보기’는 고정된 가상 데이터의 UI 시연이며 실제 탐지 결과가 아닙니다.** 시연 데이터는 다운로드하지 않습니다.

## 화면 예시

아래는 좁은 화면에서 확인한 실제 실행 화면입니다. 가상 데이터로 UI를 시연한 캡처이며, 탐지·가림 알고리즘 검증 결과가 아닙니다.

| 원본 입력 화면 | 결과 화면 |
| --- | --- |
| ![원본 입력 화면](docs/ui-demo.jpg) | ![가림 결과 예시 화면](docs/ui-result.jpg) |

‘예시 결과 보기’를 누르면 다음 가상 데이터로 원본·가림 결과와 2건의 처리 건수를 확인할 수 있습니다.

| 원본 | 전체 가림 예시 |
| --- | --- |
| `연락처: 010-1234-5678` | `연락처: [전화번호 가림]` |
| `이메일: sample@example.com` | `이메일: [이메일 가림]` |

## 설치 및 실행

Python 3.10 이상을 사용하세요. UI 검증 환경은 Python 3.12, Streamlit 1.41.1입니다.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

브라우저에서 `http://localhost:8501`을 여세요. 실행 명령은 저장소 최상위 폴더에서 입력합니다.

### 사용 방법

1. ‘직접 입력’ 또는 ‘TXT 파일’을 선택하고 원본을 입력합니다.
2. 사이드바에서 전화번호·이메일 중 가릴 항목과 전체·부분 가림 방식을 선택합니다.
3. ‘개인정보 가리기’를 누르고 원본과 결과를 비교합니다.
4. ‘결과 TXT 다운로드’를 눌러 UTF-8 BOM 형식으로 저장합니다.
5. 입력이나 옵션을 바꾸면 이전 결과와 다운로드가 숨겨집니다. 다시 실행해야 합니다.

TXT 업로드는 UTF-8/UTF-8 BOM/CP949/EUC-KR을 지원하며 최대 5MB입니다. PDF·이미지·이름·주소 탐지는 이번 UI 범위에 포함하지 않습니다.

## 팀원 간 연동 규약

`app.py`는 UI를 담당하고 `ui_backend.py`는 아래 함수를 불러옵니다. 탐지·가림 알고리즘을 UI에 중복 구현하지 않습니다.

**팀원 1 — `detector.py`**

```python
from detector import find_personal_info

findings = find_personal_info(text, kinds=["phone", "email"])
# 반환값은 Finding 객체의 리스트입니다.
# finding.kind: "phone" 또는 "email"
# finding.value: 발견한 원문
# finding.start / finding.end: 시작 포함 / 끝 미포함 문자 위치
# finding.line / finding.column: 줄·열 위치
# 탐지 결과가 없으면 []를 반환합니다.
```

**팀원 2 — `masker.py`**

```python
from detector import Finding

def mask_personal_info(text: str, detections: list[Finding], mode: str = "full") -> str:
    # mode: "full" 또는 "partial"
    # 가림 처리한 전체 문자열을 반환합니다.
    # 탐지 결과가 없으면 원문을 그대로 반환합니다.
    ...
```

`full`은 정보 전체를 가리고 `partial`은 일부만 남기는 방식입니다. 구체적인 치환 규칙은 가림 모듈 담당자가 정합니다. 위 코드는 **연동 규약 설명**이며 탐지·가림 구현 코드를 대신하지 않습니다.

**팀원 4 — 기존 `file_handler.py`**

- `read_txt_file(uploaded_file) -> str`: 업로드 파일 읽기
- `make_txt_bytes(text) -> bytes`: UTF-8 BOM 다운로드 데이터 생성
- `save_txt_file(text, file_path)`: 로컬 파일 저장 함수 (UI에서는 다운로드를 사용)

## 구조

```text
app.py                    # 팀원 3: Streamlit 화면
ui_backend.py             # 팀원 3: 탐지·가림 모듈 연결
file_handler.py           # 팀원 4: 기존 TXT 처리
detector.py               # 팀원 1: 기존 탐지 모듈과 연결
masker.py                 # 팀원 2: 연동 예정
.streamlit/config.toml    # 화면 테마, 업로드 제한, 로컬 실행 설정
requirements.txt          # 실행 패키지
requirements-dev.txt      # 테스트 패키지
tests/test_ui.py          # 화면 상호작용 및 연동 검증
```

## 테스트

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

화면 테스트에는 가짜 탐지·가림 모듈을 주입하여 UI와 모듈의 연결, 옵션 전달, 결과 표시와 초기화를 검증합니다. 실제 `detector.py`와 가짜 가림 모듈을 조합한 연동 테스트도 포함합니다. 실제 가림 모듈을 통합한 후 전체 동작을 별도로 확인해야 합니다.

## 데이터 처리

UI는 입력을 외부 API로 보내거나 디스크에 자동 저장하지 않습니다. 기본 설정은 로컬 주소 `127.0.0.1`에서 실행하며 Streamlit 사용 통계 수집을 끕니다. 서버에 배포하면 입력은 해당 서버에서 처리됩니다. 입력과 결과는 세션 메모리에 남을 수 있으며 ‘입력 초기화’로 현재 입력과 결과를 지울 수 있습니다. 자동 탐지는 정보를 놓칠 수 있으므로 공유 전 결과를 직접 확인하세요.

## 참고 자료

- [Streamlit 공식 문서](https://docs.streamlit.io/)
- [Streamlit AppTest](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest)
- [Python importlib](https://docs.python.org/3/library/importlib.html)
- [Python pathlib](https://docs.python.org/3/library/pathlib.html)
- UI의 탐지는 기존 `detector.py`, TXT 입출력은 기존 `file_handler.py`를 사용합니다.

각 담당자는 구현에 참고한 자료와 추가한 패키지 버전을 이 문서에 함께 기록해주세요.
