"""UI와 팀원 1·2의 모듈을 연결합니다. 탐지/가림 알고리즘은 포함하지 않습니다."""

from importlib import import_module


class BackendUnavailable(RuntimeError):
    """탐지/가림 모듈 또는 진입 함수가 아직 준비되지 않았습니다."""


def load_backend():
    try:
        detector = import_module("detector")
        masker = import_module("masker")
    except ModuleNotFoundError as exc:
        if exc.name not in {"detector", "masker"}:
            raise
        raise BackendUnavailable("detector.py와 masker.py가 필요합니다.") from exc
    detect = getattr(detector, "find_personal_info", None)
    mask = getattr(masker, "mask_personal_info", None)
    if not callable(detect) or not callable(mask):
        raise BackendUnavailable("README의 연동 함수 형식을 확인해주세요.")
    return detect, mask


def process_text(text, selected_types, mode, backend):
    detect, mask = backend
    detections = detect(text, kinds=selected_types)
    if not isinstance(detections, list):
        raise ValueError("탐지 결과는 list여야 합니다.")
    counts = {"phone": 0, "email": 0}
    for item in detections:
        kind = getattr(item, "kind", None)
        if kind not in selected_types:
            raise ValueError("탐지 항목의 kind가 잘못되었습니다.")
        start, end = getattr(item, "start", None), getattr(item, "end", None)
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
            raise ValueError("탐지 위치가 잘못되었습니다.")
        counts[kind] += 1
    result = mask(text, detections, mode=mode)
    if not isinstance(result, str):
        raise ValueError("가림 결과는 str이어야 합니다.")
    return result, counts
