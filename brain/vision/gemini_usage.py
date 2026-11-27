from typing import Any


def _modality_name(item: Any) -> Any:
    modality = getattr(item, "modality", None)
    return getattr(modality, "value", modality)


def extract_gemini_usage(response: Any) -> dict[str, int]:
    usage = {
        "text_input_tokens": 0,
        "image_input_tokens": 0,
        "text_output_tokens": 0,
        "image_output_tokens": 0,
        "thoughts_tokens": 0,
        "total_tokens": 0,
    }

    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return usage

    usage["total_tokens"] = getattr(meta, "total_token_count", 0) or 0
    usage["thoughts_tokens"] = getattr(meta, "thoughts_token_count", 0) or 0

    for attr, prefix in (
        ("prompt_tokens_details", "input"),
        ("candidates_tokens_details", "output"),
    ):
        for item in getattr(meta, attr, None) or []:
            count = getattr(item, "token_count", 0) or 0
            modality = _modality_name(item)
            if modality == "TEXT":
                usage[f"text_{prefix}_tokens"] += count
            elif modality == "IMAGE":
                usage[f"image_{prefix}_tokens"] += count

    return usage