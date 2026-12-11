"""팀원 3: 개인정보 가림 도구의 Streamlit 사용자 화면."""

from hashlib import sha256
from pathlib import Path

import streamlit as st

from file_handler import make_txt_bytes, read_txt_file
from ui_backend import BackendUnavailable, load_backend, process_text


SAMPLE_TEXT = "회의 자료 공유 안내\n연락처: 010-1234-5678\n이메일: sample@example.com\n내일 오후 2시에 만나요."
LABELS = {"phone": "전화번호", "email": "이메일"}


def reset_input():
    st.session_state["source_text"] = ""
    st.session_state.pop("result", None)
    st.session_state["upload_version"] = st.session_state.get("upload_version", 0) + 1


def show_example():
    # 고정된 가상 데이터의 화면 예시이며, 사용자 입력을 처리하지 않습니다.
    st.session_state["source_text"] = SAMPLE_TEXT
    st.session_state["input_method"] = "직접 입력"
    st.session_state["phone"] = True
    st.session_state["email"] = True
    st.session_state["mask_mode"] = "전체 가림"
    st.session_state["result"] = {
        "signature": signature(SAMPLE_TEXT, ["phone", "email"], "full", "직접 입력"),
        "text": SAMPLE_TEXT.replace("010-1234-5678", "[전화번호 가림]").replace(
            "sample@example.com", "[이메일 가림]"
        ),
        "counts": {"phone": 1, "email": 1},
        "demo": True,
    }


def signature(text, selected_types, mode, input_method):
    return sha256(repr((text, selected_types, mode, input_method)).encode("utf-8")).hexdigest()


def main():
    st.set_page_config(page_title="개인정보 가림 도구", page_icon="🔒", layout="wide")
    st.title("🔒 개인정보 가림 도구")
    st.caption("공유하기 전, 전화번호와 이메일을 확인하고 가려보세요.")

    try:
        backend = load_backend()
        backend_ready = True
    except BackendUnavailable:
        backend = None
        backend_ready = False

    if not backend_ready:
        st.info("실제 개인정보 처리 기능은 연결 준비 중입니다. ‘예시 결과 보기’로 화면을 확인할 수 있어요.")

    st.session_state.setdefault("phone", True)
    st.session_state.setdefault("email", True)
    with st.sidebar:
        st.header("가림 설정")
        st.caption("가릴 항목")
        phone = st.checkbox("전화번호", key="phone")
        email = st.checkbox("이메일", key="email")
        mode_label = st.radio("가림 방식", ["전체 가림", "부분 가림"], key="mask_mode")
        st.divider()
        st.button("예시 결과 보기", key="example", on_click=show_example, use_container_width=True)
        st.button("입력 초기화", key="reset", on_click=reset_input, use_container_width=True)
        st.caption("기본 로컬 실행에서는 입력 내용을 외부 API로 전송하거나 별도 파일로 저장하지 않습니다.")

    selected_types = [kind for kind, enabled in (("phone", phone), ("email", email)) if enabled]
    mode = "full" if mode_label == "전체 가림" else "partial"
    method = st.radio("입력 방식", ["직접 입력", "TXT 파일"], horizontal=True, key="input_method")

    left, right = st.columns(2, gap="large")
    source = ""
    filename = "masked_result.txt"
    input_error = False
    with left:
        st.subheader("1. 원본 입력")
        if method == "직접 입력":
            source = st.text_area(
                "원본 텍스트", key="source_text", height=280,
                placeholder="개인정보를 가릴 텍스트를 입력하세요.",
            )
        else:
            uploaded = st.file_uploader(
                "TXT 파일 선택", type=["txt"],
                key=f"upload_{st.session_state.get('upload_version', 0)}",
                help="UTF-8 또는 CP949/EUC-KR 인코딩의 TXT 파일을 지원합니다.",
            )
            if uploaded is not None:
                try:
                    source = read_txt_file(uploaded)
                    filename = f"{Path(uploaded.name).stem}_masked.txt"
                    st.text_area("파일 원본", value=source, height=220, disabled=True)
                except ValueError:
                    input_error = True
                    st.error("파일을 읽을 수 없습니다. UTF-8 또는 CP949 형식의 TXT 파일인지 확인해주세요.")
        st.caption(f"입력 글자 수: {len(source):,}자")
        submitted = st.button(
            "개인정보 가리기", key="submit", type="primary", use_container_width=True,
            disabled=not backend_ready or input_error,
        )

    current_signature = signature(source, selected_types, mode, method)
    if submitted:
        st.session_state.pop("result", None)
        if not source.strip():
            st.warning("처리할 텍스트를 입력하거나 TXT 파일을 선택해주세요.")
        elif not selected_types:
            st.warning("가릴 항목을 하나 이상 선택해주세요.")
        else:
            try:
                with st.spinner("개인정보를 확인하고 있습니다..."):
                    masked, counts = process_text(source, selected_types, mode, backend)
                st.session_state["result"] = {
                    "signature": current_signature, "text": masked,
                    "counts": counts, "demo": False,
                }
            except Exception:
                # 입력 개인정보나 백엔드 오류 세부 내용을 화면/로그에 노출하지 않습니다.
                st.error("처리 중 오류가 발생했습니다. 탐지·가림 모듈 연결 상태를 확인해주세요.")

    result = st.session_state.get("result")
    with right:
        st.subheader("2. 가림 결과")
        if not result or result["signature"] != current_signature or input_error:
            if result:
                st.session_state.pop("result", None)
                st.info("입력 또는 설정이 바뀌었습니다. 다시 실행해주세요.")
            else:
                st.info("실행하면 이곳에서 결과를 확인할 수 있어요.")
        else:
            if result["demo"]:
                st.warning("화면 시연용 예시입니다. 실제 탐지·가림 기능의 실행 결과가 아닙니다.")
            counts = result["counts"]
            metrics = st.columns(3)
            metrics[0].metric("전체", f"{sum(counts.values())}건")
            for column, kind in zip(metrics[1:], ("phone", "email")):
                column.metric(LABELS[kind], f"{counts.get(kind, 0)}건")
            st.text_area("처리 결과", value=result["text"], height=280, disabled=True)
            if result["demo"]:
                st.caption("실제 처리 기능을 연결하면 결과를 TXT 파일로 내려받을 수 있습니다.")
            else:
                if not sum(counts.values()):
                    st.info("선택한 항목에서 탐지된 개인정보가 없습니다. 공유 전에 직접 확인해주세요.")
                st.download_button(
                    "결과 TXT 다운로드", data=make_txt_bytes(result["text"]),
                    file_name=filename, mime="text/plain; charset=utf-8",
                    use_container_width=True,
                )
    st.divider()
    st.caption("자동 탐지는 일부 정보를 놓칠 수 있습니다. 공유 전 결과를 직접 확인해주세요.")


if __name__ == "__main__":
    main()
