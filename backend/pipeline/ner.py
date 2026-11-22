import os
from typing import List, Dict, Any, Optional, Union
try:
    import torch
    from transformers import pipeline
except ImportError:
    torch = None
    pipeline = None

# Bộ nhớ đệm mô hình NER Singleton để tránh nạp lại nhiều lần vào RAM
_cached_ner_pipeline = None

MODEL_NAME = "NlpHUST/ner-vietnamese-electra-base"


def get_ner_pipeline(device: Optional[str] = None):
    """
    Khởi tạo hoặc tái sử dụng Token Classification pipeline từ Hugging Face (Singleton Pattern).
    Mô hình: NlpHUST/ner-vietnamese-electra-base
    Chuyên nhận dạng thực thể tiếng Việt:
      - PERSON: Tên người
      - ORGANIZATION: Tên tổ chức, doanh nghiệp
      - LOCATION: Địa danh, địa điểm
      - MISCELLANEOUS: Thực thể khác
    """
    global _cached_ner_pipeline

    if _cached_ner_pipeline is not None:
        return _cached_ner_pipeline

    print(f"-> Đang tải mô hình Token Classification: {MODEL_NAME}...")

    # Xác định thiết bị tính toán
    if device == "cuda" and torch.cuda.is_available():
        device_idx = 0
    elif device == "cpu":
        device_idx = -1
    else:
        device_idx = 0 if torch.cuda.is_available() else -1

    _cached_ner_pipeline = pipeline(
        task="token-classification",
        model=MODEL_NAME,
        aggregation_strategy="simple",
        device=device_idx
    )

    dev_name = "GPU (CUDA)" if device_idx >= 0 else "CPU"
    print(f"✓ Đã sẵn sàng Hugging Face NER pipeline trên {dev_name}: {MODEL_NAME}")
    return _cached_ner_pipeline


def extract_entities(text: str, device: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Trích xuất toàn bộ thực thể có tên trong văn bản tiếng Việt.

    Parameters
    ----------
    text : str
        Đoạn văn bản tiếng Việt cần trích xuất.

    Returns
    -------
    list of dict
        Danh sách các thực thể:
        [
            {
                "entity_group": "PERSON" | "ORGANIZATION" | "LOCATION" | "MISCELLANEOUS",
                "word": str,
                "score": float,
                "start": int,
                "end": int
            }
        ]
    """
    if not text or not text.strip():
        return []

    ner_pipe = get_ner_pipeline(device=device)
    raw_entities = ner_pipe(text)

    cleaned_entities = []
    for ent in raw_entities:
        cleaned_entities.append({
            "entity_group": ent.get("entity_group"),
            "word": ent.get("word", "").strip(),
            "score": round(float(ent.get("score", 0.0)), 4),
            "start": int(ent.get("start", 0)),
            "end": int(ent.get("end", 0))
        })

    return cleaned_entities


def extract_persons(text: str, device: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Chỉ trích xuất các thực thể Tên người (PERSON) để phục vụ gán Người phụ trách (Assignee).
    """
    all_ents = extract_entities(text, device=device)
    persons = [ent for ent in all_ents if ent["entity_group"] == "PERSON"]
    return persons

