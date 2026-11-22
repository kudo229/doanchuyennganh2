import sys, importlib.util, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root))
from backend.nlp_summary.relevance import is_social_only
from backend.nlp_summary.content_selector import select_content,SelectorConfig
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.sentence_classifier import predict_rules

class Regression(unittest.TestCase):
    def test_social_vs_substantive(self):
        for text in ('Alo, chào Thảo.','Anh Phong đây.','Dạ em chào anh Phong.','Tuyệt vời, cảm ơn em nhiều nhé.','Chúc em một ngày làm việc vui vẻ.','Dạ em cảm ơn anh Phong.','Em chào anh nha.'):
            self.assertTrue(is_social_only(text),text)
        for text in ('Tốt lắm, em gửi báo cáo trước thứ Tư nhé.','Cảm ơn, nhưng nhóm chưa duyệt phương án.','Dạ em đã hoàn thành khảo sát khách hàng.','Chào Lan, mạng đã sập.'):
            self.assertFalse(is_social_only(text),text)
    def test_progress_retained_social_neighbors_excluded(self):
        texts=['Alo, chào Thảo.','Em vừa hoàn thành khảo sát khách hàng.','Dạ em chào anh Phong.','Thảo nộp kịch bản trước thứ Tư.','Nam cấu hình máy chủ trước ngày 22/11.','Dạ em cảm ơn anh Phong.']
        units=split_segments([dict(id=i,sequence_order=i,speaker='A',text=t,start=None,end=None) for i,t in enumerate(texts)])
        result=select_content(units,predict_rules,lambda t:len(t.split()),config=SelectorConfig(token_budget=50))
        self.assertTrue(any('khảo sát' in u.text for u in result['units']))
        self.assertFalse(any(is_social_only(u.text) for u in result['units']))
        self.assertLessEqual(result['selected_token_count'],50)
        self.assertTrue(all(u in units for u in result['units']))
    def test_all_social_has_no_substantive_summary(self):
        units=split_segments([dict(id=1,sequence_order=0,speaker='A',text='Chào Lan.',start=None,end=None)])
        with self.assertRaises(ValueError):
            select_content(units,predict_rules,lambda t:len(t.split()))

if __name__=='__main__':unittest.main()
