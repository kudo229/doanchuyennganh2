"""Rule baseline and portable TF-IDF + multinomial LR inference (JSON, no pickle)."""
from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
import re
import unicodedata

LABELS = ('GIAO_VIEC', 'KHAC', 'QUYET_DINH', 'THAO_LUAN')
TOKEN_PATTERN = r'(?u)\b\w+\b'


def normalize(text):
    return unicodedata.normalize('NFC', text).lower()


def predict_rules(text):
    t = normalize(text).strip()
    if re.search(r'^(chào|cảm ơn|buổi họp kết thúc|mình bắt đầu|mọi người nghe rõ)',t) and len(t.split()) < 22:
        label='KHAC'
    elif re.search(r'(đã hoàn thành|đã được kiểm tra|chưa nhận|không nên tự gán|không cần tạo lại|chưa cam kết|có nên|hay mình|chưa được duyệt|chưa phải)',t):
        label='THAO_LUAN'
    elif re.search(r'(nhóm (thống nhất|chọn|đổi|hủy|chấp nhận)|thống nhất|chỉ xem xét|không chia sẻ|không lưu|nhiệm vụ .+ được hủy|chưa mở bán|bản đầu chỉ|báo cáo (chỉ|phải|tách)|bản thử nghiệm chỉ|video nằm ngoài|bộ bàn giao gồm|dùng cùng bản|tập test cuối phải|đánh giá riêng)',t):
        label='QUYET_DINH'
    elif re.search(r'(trước (ngày|thứ)|trong ngày hôm nay|vào ngày mai|gửi .+ sau khi|tổng hợp .+ sau khi|chưa chốt hạn|sớm nhất có thể|ghi .+ khi .+ xong|ghi phiên bản)',t):
        label='GIAO_VIEC'
    else:
        label='THAO_LUAN'
    return {'label':label,'probabilities':{x:float(x==label) for x in LABELS},
            'method':'rules_v1','probability_kind':'one_hot_rule_decision_not_calibrated'}


class SentenceClassifier:
    def __init__(self, artifact):
        if artifact.get('schema_version')!='1.0' or artifact.get('kind') not in ('tfidf_multinomial_lr','tfidf_multinomial_nb','tfidf_linear_svm'):
            raise ValueError('Unsupported classifier JSON artifact')
        self.artifact=artifact
        self.labels=artifact['labels']; self.vocabulary=artifact['vocabulary']
        self.idf=artifact['idf']; self.coef=artifact['coef']; self.intercept=artifact['intercept']
        n=len(self.vocabulary)
        if sorted(self.labels)!=sorted(LABELS) or len(set(self.labels))!=4:
            raise ValueError('Artifact must contain exactly four labels')
        if sorted(self.vocabulary.values())!=list(range(n)):
            raise ValueError('Invalid vocabulary indices')
        if len(self.idf)!=n or len(self.coef)!=4 or any(len(c)!=n for c in self.coef) or len(self.intercept)!=4:
            raise ValueError('Invalid model dimensions')
        if any(not math.isfinite(x) for row in [self.idf,self.intercept,*self.coef] for x in row):
            raise ValueError('Nonfinite model coefficients')
        feature_config=artifact.get('feature_config',{})
        if feature_config.get('ngram_range') not in ([1,1],[1,2]) or feature_config!={
            'token_pattern':TOKEN_PATTERN,'ngram_range':feature_config.get('ngram_range'),
            'sublinear_tf':True,'norm':'l2','normalization':'NFC_lower'}:
            raise ValueError('Unsupported feature configuration')

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding='utf-8-sig')))

    def predict(self,text):
        words=re.findall(TOKEN_PATTERN,normalize(text))
        terms=words+([' '.join(pair) for pair in zip(words,words[1:])] if self.artifact['feature_config']['ngram_range'][1]==2 else [])
        counts=Counter(self.vocabulary[w] for w in terms if w in self.vocabulary)
        features={i:(1+math.log(c))*self.idf[i] for i,c in counts.items()}
        norm=math.sqrt(sum(v*v for v in features.values()))
        if norm: features={i:v/norm for i,v in features.items()}
        logits=[b+sum(row[i]*v for i,v in features.items()) for row,b in zip(self.coef,self.intercept)]
        label=self.labels[max(range(len(logits)),key=lambda i:logits[i])]
        if self.artifact['kind']=='tfidf_linear_svm':
            return {'label':label,'probabilities':{x:float(x==label) for x in self.labels},
                    'decision_scores':dict(zip(self.labels,logits)),'method':'tfidf_svm',
                    'probability_kind':'one_hot_margin_decision_not_calibrated'}
        exp=[math.exp(x-max(logits)) for x in logits]; total=sum(exp)
        probabilities=dict(zip(self.labels,[x/total for x in exp]))
        return {'label':max(probabilities,key=probabilities.get),'probabilities':probabilities,
                'method':'tfidf_nb' if self.artifact['kind']=='tfidf_multinomial_nb' else 'tfidf_lr',
                'probability_kind':'uncalibrated_model_probability'}
