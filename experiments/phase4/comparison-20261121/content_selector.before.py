"""Guided content selection; keeps provenance and correction context, not gold labels."""
from dataclasses import asdict, dataclass
import math
import re
from .preprocessing import tokens
from .textrank import summarize_textrank, TextRankConfig


@dataclass(frozen=True)
class SelectorConfig:
    token_budget:int=192
    centrality_weight:float=0.35
    decision_weight:float=0.40
    action_weight:float=0.40
    other_penalty:float=0.20
    correction_bonus:float=0.20
    action_overlap_weight:float=0.15
    context_radius:int=1

    def validate(self):
        if type(self.token_budget)!=int or self.token_budget<8 or type(self.context_radius)!=int or not 0<=self.context_radius<=2:
            raise ValueError('Invalid selector budget/context')
        for k,v in asdict(self).items():
            if k not in ('token_budget','context_radius') and (not math.isfinite(v) or v<0):
                raise ValueError('Selector weights must be finite and nonnegative')


def select_content(units,predict,count_tokens,actions=None,config=None):
    config=config or SelectorConfig(); config.validate()
    if not units: raise ValueError('No content to select')
    ranked=summarize_textrank(units,TextRankConfig(max_syllables=sum(len(tokens(u.text)) for u in units)+1,
        max_sentences=len(units),redundancy_threshold=1.0))
    central={u['unit_id']:u['score'] for u in ranked['selected_units']}
    largest=max(central.values(),default=1)
    action_terms=set()
    if actions is not None:
        if not isinstance(actions,list): raise ValueError('actions must be null or a list')
        for action in actions:
            if not isinstance(action,dict): raise ValueError('Invalid part-3 action')
            action_terms.update(tokens(' '.join(str(action.get(k) or '') for k in ('assignee','task','deadline_raw','deadline_date'))))
    candidates=[]
    for i,u in enumerate(units):
        pred=predict(u.text); probabilities=pred['probabilities']
        if pred['label'] not in probabilities or set(probabilities)!=set(('GIAO_VIEC','KHAC','QUYET_DINH','THAO_LUAN')) or any(not math.isfinite(x) or not 0<=x<=1 for x in probabilities.values()) or not math.isclose(sum(probabilities.values()),1,abs_tol=1e-6):
            raise ValueError('Invalid classifier probabilities')
        correction=bool(re.search(r'(hủy|đổi sang|chuyển sang|dời hạn|thay cho|thay vì)',u.text.lower()))
        lexical=set(tokens(u.text)); overlap=len(lexical&action_terms)/max(1,len(lexical))
        score=(config.centrality_weight*central.get(u.unit_id,0)/largest+
               config.decision_weight*probabilities['QUYET_DINH']+
               config.action_weight*probabilities['GIAO_VIEC']-
               config.other_penalty*probabilities['KHAC']+
               config.correction_bonus*correction+config.action_overlap_weight*overlap)
        candidates.append({'index':i,'unit_id':u.unit_id,'score':score,'prediction':pred,'correction_signal':correction})
    chosen=set(); reasons={}
    def rendered(indices): return '\n'.join(f'{units[i].speaker}: {units[i].text}' for i in sorted(indices))
    def add(i,reason):
        if i in chosen: return True
        if count_tokens(rendered(chosen|{i}))>config.token_budget: return False
        if (units[i].speaker,tuple(tokens(units[i].text))) in {(units[j].speaker,tuple(tokens(units[j].text))) for j in chosen}: return False
        chosen.add(i); reasons[i]=reason; return True
    # Reserve content types before filling remaining budget. Fixed pilot weights,
    # not claimed to be tuned hyperparameters or semantic resolution of conflicts.
    for label in ('QUYET_DINH','GIAO_VIEC','THAO_LUAN'):
        eligible=[c for c in candidates if c['prediction']['label']==label]
        if eligible:
            item=max(eligible,key=lambda c:(c['score'],-c['index']))
            add(item['index'],'reserved_'+label)
    for item in sorted(candidates,key=lambda c:(-c['score'],c['index'])):
        if item['prediction']['label']=='KHAC': continue
        i=item['index']
        if add(i,'ranked') and (item['correction_signal'] or item['prediction']['label'] in ('GIAO_VIEC','QUYET_DINH')):
            for distance in range(1,config.context_radius+1):
                for neighbor in (i-distance,i+distance):
                    if 0<=neighbor<len(units): add(neighbor,'adjacent_context')
    if not chosen: raise ValueError('No complete unit fits selector budget')
    indices=sorted(chosen)
    return {'units':[units[i] for i in indices], 'selected_units':[{**units[i].to_dict(),'selection_reason':reasons[i],
        'score':candidates[i]['score'],'prediction':candidates[i]['prediction']} for i in indices],
        'predictions':candidates,'selected_token_count':count_tokens(rendered(chosen)),
        'config':asdict(config),'part3_actions_available':actions is not None,
        'limitations':['Correction signals retain context but do not prove which decision is final.',
                      'Fixed pilot weights; not tuned on a validated development set.']}
