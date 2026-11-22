"""Core baseline checks use only the Python standard library."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.nlp_summary.preprocessing import split_segments, tokens
from backend.nlp_summary.textrank import TextRankConfig, summarize_textrank
from backend.nlp_summary.vit5 import ViT5Config, ViT5Summarizer, pack_chunks, map_reduce


def segments(*texts):
    return [{"id":i+1, "sequence_order":i, "speaker":"Người nói A", "text":t,
             "start":None, "end":None} for i,t in enumerate(texts)]


class PreprocessingTests(unittest.TestCase):
    def test_exact_unicode_offsets_and_no_mutation(self):
        source = segments("  Chào 👋. Nam nộp trước 20/11.\nKhông đổi hạn!  ")
        original = copy.deepcopy(source)
        units = split_segments(source)
        self.assertEqual([u.text for u in units], ["Chào 👋.", "Nam nộp trước 20/11.", "Không đổi hạn!"])
        for u in units:
            self.assertEqual(source[0]["text"][u.char_start:u.char_end], u.text)
        self.assertEqual(source, original)

    def test_order_and_segment_time_not_sentence_time(self):
        source = segments("Nam làm.", "Lan kiểm tra.")
        source[0].update(start=1, end=10)
        units = split_segments(list(reversed(source)))
        self.assertEqual([u.segment_id for u in units], [1,2])
        self.assertEqual((units[0].start,units[0].end), (1,10))

    def test_empty_and_decimal(self):
        self.assertEqual(split_segments(segments("   ")), [])
        self.assertEqual(len(split_segments(segments("Chi phí là 3.5 triệu."))), 1)

    def test_invalid_identity_and_timestamps(self):
        for mutation in (lambda s:s[1].update(id=1), lambda s:s[1].update(sequence_order=0),
                         lambda s:s[0].update(start=4,end=2), lambda s:s[0].update(start=float('nan'),end=2)):
            source=segments("A.","B."); mutation(source)
            with self.assertRaises(ValueError): split_segments(source)


class TextRankTests(unittest.TestCase):
    def test_budget_sources_determinism(self):
        units=split_segments(segments("Nam làm giao diện.","Giao diện cần kiểm thử.","Lan kiểm thử giao diện.","Máy in đang hỏng."))
        cfg=TextRankConfig(max_syllables=12,max_sentences=2)
        a=summarize_textrank(units,cfg); b=summarize_textrank(units,cfg)
        self.assertEqual(a,b)
        self.assertLessEqual(len(tokens(a['summary'])),12)
        self.assertLessEqual(len(a['selected_units']),2)
        selected=[u['segment_id'] for u in a['selected_units']]
        self.assertEqual(selected,sorted(selected))
        self.assertTrue(all(u['text'] in a['summary'] for u in a['selected_units']))
        self.assertTrue(a['diagnostics']['converged'])
        self.assertNotIn(4, selected)  # Isolated content must not outrank the connected topic.

    def test_duplicate_and_dangling(self):
        result=summarize_textrank(split_segments(segments("Nam làm giao diện.","Nam làm giao diện.","Cà phê.")))
        self.assertEqual(result['diagnostics']['unique_units'],2)
        self.assertEqual(result['summary'].count('Nam làm giao diện.'),1)

    def test_empty_and_budget_never_silently_clip(self):
        with self.assertRaises(ValueError): summarize_textrank([])
        with self.assertRaises(ValueError): summarize_textrank(split_segments(segments("Nam hoàn thành giao diện.")),TextRankConfig(max_syllables=1))
        with self.assertRaises(ValueError): summarize_textrank(split_segments(segments("A.","B.")),TextRankConfig(max_units=1))

    def test_invalid_config(self):
        for cfg in (TextRankConfig(max_syllables=0),TextRankConfig(damping=1),TextRankConfig(redundancy_threshold=2)):
            with self.assertRaises(ValueError): cfg.validate()


class ChunkingTests(unittest.TestCase):
    @staticmethod
    def count(t): return len(t.split())+1  # Simulate one EOS token; NOT model inference.

    def test_all_text_fits_and_no_tail_loss(self):
        text=["một hai ba bốn năm sáu bảy tám", "chín mười", "mười_một"]
        chunks=pack_chunks(text,self.count,5)
        self.assertTrue(all(self.count(c)<=5 for c in chunks))
        self.assertEqual(' '.join(' '.join(chunks).split()),' '.join(text))

    def test_empty_and_unrepresentable_word(self):
        self.assertEqual(pack_chunks([' '],self.count,5),[])
        with self.assertRaises(ValueError): pack_chunks(['siêudài'],len,2)

    def test_hierarchical_generation_keeps_last_chunk(self):
        calls=[]
        def generate(t): calls.append(t); return t.split()[-1]
        result,trace=map_reduce(['a b c d e f g h i j'],self.count,generate,5,4)
        self.assertEqual(result,'j')
        self.assertEqual(trace[0]['chunks'],3)
        self.assertTrue(any('j' in c for c in calls))

    def test_noncontracting_empty_and_round_limit_fail(self):
        with self.assertRaises(RuntimeError): map_reduce(['a b c d e f'],self.count,lambda x:x,4,3)
        with self.assertRaises(RuntimeError): map_reduce(['a b'],self.count,lambda x:'',4,3)
        with self.assertRaises(RuntimeError): map_reduce(['a b c d e f'],self.count,lambda x:x.split()[0],4,0)

    def test_lazy_import_config(self):
        obj=ViT5Summarizer()
        self.assertIsNone(obj.model)
        # Run in a clean interpreter; other integration modules may already
        # have imported backend.pipeline during unittest collection.
        import subprocess
        probe = subprocess.run([sys.executable, '-c',
            "import sys; from backend.nlp_summary.vit5 import ViT5Summarizer; "
            "obj=ViT5Summarizer(); assert obj.model is None; "
            "assert 'backend.pipeline' not in sys.modules"], cwd=ROOT,
            capture_output=True, text=True)
        self.assertEqual(probe.returncode, 0, probe.stderr)
        for cfg in (ViT5Config(max_input_tokens=5),ViT5Config(max_new_tokens=512),ViT5Config(device='invalid')):
            with self.assertRaises(ValueError): cfg.validate()


class RunnerTests(unittest.TestCase):
    def test_cli_with_no_gold_and_invalid_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); data=root/'dialogues.jsonl'
            record={'schema_version':'1.0','sample_id':'smoke','group_id':'g','metadata':{'review_status':'draft_pending_human_review'},'input':{'segments':segments('Nam thiết kế giao diện.','Lan kiểm thử giao diện.')}}
            data.write_text(json.dumps(record,ensure_ascii=False),encoding='utf-8')
            command=[sys.executable,'-B',str(ROOT/'scripts/run_phase4_baselines.py'),'--input',str(data),'--output-dir',str(root/'runs')]
            run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(run.returncode,0,run.stderr)
            metadata=json.loads(next((root/'runs').glob('*/run.json')).read_text(encoding='utf-8'))
            self.assertFalse(metadata['quality_evaluation_performed'])
            record['input']['reference_summary']='gold must never be a feature'
            data.write_text(json.dumps(record),encoding='utf-8')
            run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
            self.assertNotEqual(run.returncode,0)


if __name__=='__main__': unittest.main()
