from pathlib import Path

# TXT 파일 읽기
def read_txt_file(uploaded_file):
    if uploaded_file is None:
        raise ValueError("파일이 선택되지 않았습니다.")

    raw_data = uploaded_file.getvalue()

    encodings = ["utf-8-sig", "utf-8", "cp949", "euc-kr"]

    for encoding in encodings:
        try:
            return raw_data.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError("파일 인코딩을 확인할 수 없습니다.")


# TXT 파일 저장
def save_txt_file(text, file_path):
    Path(file_path).write_text(text, encoding="utf-8-sig")


# 다운로드용 데이터 변환
def make_txt_bytes(text):
    return text.encode("utf-8-sig")
