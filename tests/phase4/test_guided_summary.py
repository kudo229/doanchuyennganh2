import json
from pathlib import Path
import sys
import tempfile
import unittest
from dataclasses import replace

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.sentence_classifier import predict_rules,SentenceClassifier,LABELS,TOKEN_PATTERN
from backend.nlp_summary.content_selector import select_content,SelectorConfig
from backend.nlp_summary.grounding import display_policy
from backend.nlp_summary.training_data import load_training_rows,split_development_groups


def make_units(*texts):
    return split_segments([{'id':i,'sequence_order':i,'speaker':'A','text':t,'start':None,'end':None} for i,t in enumerate(texts)])


class GuidedTests(unittest.TestCase):
    def test_rule_proposal_completion_and_decision(self):
        for text,label in [('Hay mình dùng MySQL?','THAO_LUAN'),('Lan đã hoàn thành kiểm thử.','THAO_LUAN'),
                           ('Nhóm hủy phương án SMS.','QUYET_DINH'),('Lan kiểm tra trước ngày 20/11.','GIAO_VIEC')]:
            self.assertEqual(predict_rules(text)['label'],label)

    def test_selector_budget_context_and_no_source_mutation(self):
        units=make_units('Mọi người có nghe rõ không?','Nhóm chọn PostgreSQL.','Nhưng máy chủ không cài được dịch vụ đó.',
                         'Nhóm đổi sang MySQL.','Lan kiểm tra trước ngày 20/11.','Khách cần báo cáo rõ ràng.')
        result=select_content(units,predict_rules,lambda t:len(t.split())+1,config=SelectorConfig(token_budget=50))
        self.assertLessEqual(result['selected_token_count'],50)
        self.assertTrue(any(u['text']=='Nhóm đổi sang MySQL.' for u in result['selected_units']))
        self.assertEqual([u.sequence_order for u in result['units']],sorted(u.sequence_order for u in result['units']))
        self.assertFalse(result['part3_actions_available'])
        self.assertTrue(all(u in units for u in result['units']))

    def test_part3_empty_vs_unavailable_and_budget_error(self):
        units=make_units('Lan kiểm tra trước ngày 20/11.')
        result=select_content(units,predict_rules,lambda t:len(t.split())+1,actions=[])
        self.assertTrue(result['part3_actions_available'])
        with self.assertRaises(ValueError):select_content(units,predict_rules,lambda t:1000)

    def test_identical_words_by_different_speakers_are_not_dropped(self):
        units=make_units('Tôi làm trước ngày 20/11.','Tôi làm trước ngày 20/11.')
        units[1]=replace(units[1],speaker='B')
        result=select_content(units,predict_rules,lambda t:len(t.split())+1)
        self.assertEqual(len(result['units']),2)

    def test_grounding_flags_new_date_but_does_not_certify_swapped_person(self):
        units=make_units('Long quay video trước ngày 23/11.','Yến soạn kịch bản trước ngày 20/11.')
        bad=display_policy('Ngày 12/10, Trường Đại Học ra mắt sản phẩm.',units)
        self.assertTrue(bad['grounding_check']['surface_flags_detected'])
        self.assertIn('12/10',bad['grounding_check']['unseen_numeric_expressions'])
        swapped=display_policy('Yến quay video trước ngày 23/11.',units)
        self.assertFalse(swapped['generation_promoted_automatically'])
        self.assertFalse(swapped['grounding_check']['factuality_verified'])
        self.assertTrue(swapped['requires_human_review'])
        self.assertNotEqual(swapped['generated_summary'],swapped['display_summary'])

    def test_lowercase_vietnamese_not_mistaken_for_proper_name(self):
        result=display_policy('đã kiểm tra hệ thống',make_units('Chưa có dữ liệu.'))
        self.assertEqual(result['grounding_check']['unseen_capitalized_spans'],[])

    def test_json_model_probabilities_and_validation(self):
        artifact={'schema_version':'1.0','kind':'tfidf_multinomial_lr','labels':list(LABELS),
            'vocabulary':{'lan':0},'idf':[1.0],'coef':[[2.0],[0.0],[0.0],[0.0]],'intercept':[0.0]*4,
            'feature_config':{'token_pattern':TOKEN_PATTERN,'ngram_range':[1,2],'sublinear_tf':True,'norm':'l2','normalization':'NFC_lower'}}
        model=SentenceClassifier(artifact)
        self.assertEqual(model.predict('LAN')['label'],'GIAO_VIEC')
        self.assertAlmostEqual(sum(model.predict('unknown')['probabilities'].values()),1)
        artifact['coef'][0].append(2)
        with self.assertRaises(ValueError): SentenceClassifier(artifact)

    def test_group_split_no_leakage(self):
        rows=[{'group_id':f'g{i}','label':label,'text':str(i)} for i in range(10) for label in LABELS for _ in range(2)]
        train,dev=split_development_groups(rows)
        self.assertFalse({r['group_id'] for r in train}&{r['group_id'] for r in dev})
        self.assertEqual(len(train)+len(dev),len(rows))
        self.assertEqual((train,dev),split_development_groups(rows))

    def test_draft_refusal_and_alignment(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);d=root/'d.jsonl';a=root/'a.jsonl'
            sample={'schema_version':'1.0','sample_id':'s','group_id':'g','input':{'segments':[{'id':1,'sequence_order':0,'speaker':'A','text':'Lan làm.','start':None,'end':None}]}}
            annotation={'schema_version':'1.0','sample_id':'s','review_status':'draft_pending_human_review','units':[{'segment_id':1,'text':'Lan làm.','label':'GIAO_VIEC'}]}
            d.write_text(json.dumps(sample),encoding='utf-8');a.write_text(json.dumps(annotation),encoding='utf-8')
            with self.assertRaises(ValueError):load_training_rows(d,a)
            rows,drafts=load_training_rows(d,a,True);self.assertEqual(drafts,['s'])
            annotation['units'][0]['text']='Wrong source';a.write_text(json.dumps(annotation),encoding='utf-8')
            with self.assertRaises(ValueError):load_training_rows(d,a,True)


if __name__=='__main__':unittest.main()
