def mask_personal_info(text, detections, mode="full"):

    if mode not in ("full", "partial"):
        raise ValueError("잘못된 가림 방식입니다.")

    result = text

    for item in sorted(detections, key=lambda f: f.start, reverse=True):

        start = item.start
        end = item.end
        kind = item.kind
        value = item.value

        if text[start:end] != value:
            raise ValueError("개인정보 위치가 일치하지 않습니다.")

        if mode == "full":
            replacement = "***"

        elif mode == "partial":

            if kind == "phone":
                digit_positions = [
                    i for i, char in enumerate(value) if char.isdigit()
                ]

                if len(digit_positions) > 7:
                    hidden = set(digit_positions[3:-4])
                else:
                    hidden = set(digit_positions)

                replacement = "".join(
                    "*" if i in hidden else char
                    for i, char in enumerate(value)
                )

            elif kind == "email":
                local, separator, domain = value.partition("@")

                if separator:
                    replacement = (
                        (local[0] if local else "")
                        + "***"
                        + "@"
                        + domain
                    )
                else:
                    replacement = "*" * len(value)

            else:
                replacement = "***"

        result = result[:start] + replacement + result[end:]

    return result
