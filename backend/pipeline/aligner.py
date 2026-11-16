from typing import List, Dict, Any, Optional

def compute_overlap(start1: float, end1: float, start2: float, end2: float) -> float:
    """
    Tính khoảng thời gian chồng lấn (overlap duration) giữa 2 đoạn thời gian.
    """
    overlap_start = max(start1, start2)
    overlap_end = min(end1, end2)
    return max(0.0, overlap_end - overlap_start)


def align_segments_with_speakers(
    transcript_segments: List[Dict[str, Any]],
    diarization_turns: List[Dict[str, Any]],
    default_speaker: str = "Người nói A"
) -> List[Dict[str, Any]]:
    """
    Thuật toán Maximum Overlap Alignment:
    Ghép từng đoạn câu thoại của Whisper vào người nói phù hợp nhất của Pyannote.

    Nguyên lý:
    1. Với mỗi câu thoại [start_seg, end_seg], tính tổng thời gian chồng lấn
       với tất cả các lượt nói (turns) của từng người.
    2. Người có tổng thời gian chồng lấn lớn nhất (Maximum Overlap) sẽ được gán cho câu thoại đó.
    3. Nếu câu thoại nằm ngoài khoảng thời gian phân đoạn (ví dụ không có turn nào trùng),
       tìm lượt nói gần nhất (Nearest Turn) để gán.
    4. Nếu vẫn không tìm được, gán cho người nói gần nhất trước đó hoặc default_speaker.

    Parameters
    ----------
    transcript_segments : list of dict
        Danh sách câu thoại từ Whisper: [{'start': 0.0, 'end': 3.2, 'text': '...', 'words': [...]}, ...]
    diarization_turns : list of dict
        Danh sách lượt nói từ Pyannote: [{'start': 0.5, 'end': 4.0, 'speaker': 'Người nói A'}, ...]
    default_speaker : str, default 'Người nói A'

    Returns
    -------
    list of dict
        Danh sách câu thoại đã được gán nhãn người nói chính xác:
        [{'start': 0.0, 'end': 3.2, 'speaker': 'Người nói A', 'text': '...'}, ...]
    """
    aligned_segments = []
    last_assigned_speaker = default_speaker

    for idx, seg in enumerate(transcript_segments):
        seg_start = float(seg["start"])
        seg_end = float(seg["end"])
        seg_text = seg.get("text", "").strip()

        # 1. Tính toán điểm chồng lấn cho từng người nói
        speaker_overlap_scores: Dict[str, float] = {}

        for turn in diarization_turns:
            turn_start = float(turn["start"])
            turn_end = float(turn["end"])
            spk = turn.get("speaker", default_speaker)

            overlap_sec = compute_overlap(seg_start, seg_end, turn_start, turn_end)
            if overlap_sec > 0:
                speaker_overlap_scores[spk] = speaker_overlap_scores.get(spk, 0.0) + overlap_sec

        # 2. Chọn người nói có overlap lớn nhất
        best_speaker = None
        if speaker_overlap_scores:
            best_speaker = max(speaker_overlap_scores, key=speaker_overlap_scores.get)

        # 3. Nếu không có overlap trực tiếp (khoảng lặng / lệch mốc giây), tìm turn gần nhất
        if not best_speaker and diarization_turns:
            seg_mid = (seg_start + seg_end) / 2.0
            closest_turn = min(
                diarization_turns,
                key=lambda t: abs(((float(t["start"]) + float(t["end"])) / 2.0) - seg_mid)
            )
            # Chỉ gán nếu khoảng cách cách không quá 3.0 giây
            closest_mid = (float(closest_turn["start"]) + float(closest_turn["end"])) / 2.0
            if abs(closest_mid - seg_mid) <= 3.0:
                best_speaker = closest_turn.get("speaker")

        # 4. Fallback về người nói vừa phát biểu trước đó hoặc mặc định
        assigned_speaker = best_speaker or last_assigned_speaker or default_speaker
        last_assigned_speaker = assigned_speaker

        aligned_segments.append({
            "id": idx + 1,
            "sequence_order": idx,
            "speaker": assigned_speaker,
            "start": round(seg_start, 2),
            "end": round(seg_end, 2),
            "text": seg_text,
            "words": seg.get("words", [])
        })

    return aligned_segments

