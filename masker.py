def mask_personal_info(text, findings, style="***"):

    result = text
    count = {"phone": 0, "email": 0}

    labels = {
        "phone": "전화번호",
        "email": "이메일"
    }

    for item in sorted(findings, key=lambda f: f.start, reverse=True):

        start = item.start
        end = item.end
        kind = item.kind

        if text[start:end] != item.value:
            raise ValueError("개인정보 위치가 일치하지 않습니다.")

        if style == "***":
            replacement = "***"
        elif style == "label":
            replacement = f"[{labels[kind]}가림]"
        else:
            raise ValueError("잘못된 가림 방식입니다.")

        result = result[:start] + replacement + result[end:]

        count[kind] = count.get(kind, 0) + 1

    return result, count
