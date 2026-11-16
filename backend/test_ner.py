import time
from backend.pipeline.ner import get_ner_pipeline, extract_entities, extract_persons

def test_ner_module():
    print("=" * 60)
    print("KIỂM THỬ PIPELINE TOKEN CLASSIFICATION: NlpHUST/ner-vietnamese-electra-base")
    print("=" * 60)

    # 1. Khởi tạo pipeline
    t0 = time.time()
    pipe = get_ner_pipeline()
    init_time = time.time() - t0
    print(f"✓ Pipeline đã nạp thành công trong {init_time:.2f} giây!\n")

    # 2. Các câu thoại mẫu thực tế từ cuộc họp
    test_sentences = [
        "A lô chào Lan, anh Tuấn đây. Dự án phần mềm tuần này tiến độ thế nào rồi em?",
        "Dạ em chào anh Tuấn, em vừa hoàn thành thiết kế giao diện cho công ty FPT rồi ạ.",
        "Vậy ngày mai thứ Sáu ngày 15/11, Lan phụ trách nộp báo cáo tài chính cho ban giám đốc nhé.",
        "Còn phần kiểm thử bảo mật và API hệ thống, anh sẽ giao cho Hoàng hoàn thành trước ngày 20/11.",
        "Hôm qua anh Tuấn và bạn Khánh Nguyên có đi công tác ở Đà Nẵng để gặp đối tác Viettel."
    ]

    for idx, sentence in enumerate(test_sentences, start=1):
        print(f"[{idx}] Câu kiểm tra: \"{sentence}\"")
        entities = extract_entities(sentence)
        persons = extract_persons(sentence)

        print(f"    -> Thực thể tìm thấy ({len(entities)}):")
        for ent in entities:
            print(f"       • [{ent['entity_group']}] '{ent['word']}' (Độ tin cậy: {ent['score'] * 100:.1f}%, Vị trí: [{ent['start']}:{ent['end']}])")
        
        person_names = [p['word'] for p in persons]
        print(f"    -> Tên người (PERSON): {person_names if person_names else 'Không có'}\n")

    print("=" * 60)
    print("✓ TẤT CẢ KIỂM THỬ TOKEN CLASSIFICATION NER ĐÃ HOÀN TẤT THÀNH CÔNG!")
    print("=" * 60)

if __name__ == "__main__":
    test_ner_module()

