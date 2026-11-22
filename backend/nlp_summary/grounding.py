"""Limited surface checks; never certify paraphrases as factually correct."""
import re
import unicodedata
from .relevance import is_social_only


def _norm(text): return ' '.join(unicodedata.normalize('NFC',text).casefold().split())


def inspect_generated(summary,units):
    source='\n'.join(u.text for u in units)
    numeric=lambda text:set(re.findall(r'\d+(?:[/:.\-]\d+)*',text))
    new_numbers=sorted(numeric(summary)-numeric(source))
    # Broad Unicode ranges accidentally include lowercase accented characters;
    # use Unicode case predicates and actual whitespace adjacency instead.
    spans=set(); chain=[]; last_end=None
    for match in re.finditer(r'\b[^\W\d_]\w*\b',summary):
        word=match.group()
        adjacent=last_end is not None and bool(summary[last_end:match.start()]) and summary[last_end:match.start()].isspace()
        if not word[0].isupper() or not adjacent:
            if len(chain)>=2:spans.add(' '.join(chain))
            chain=[]
        if word[0].isupper():chain.append(word)
        if len(word)>1 and word.isupper():spans.add(word)
        last_end=match.end()
    if len(chain)>=2:spans.add(' '.join(chain))
    new_spans=sorted(s for s in spans if _norm(s) not in _norm(source))
    return {'unseen_numeric_expressions':new_numbers,'unseen_capitalized_spans':new_spans,
        'surface_flags_detected':bool(new_numbers or new_spans),
        'factuality_verified':False,
        'limitations':['Surface checks miss swapped assignees, negation, dates written in words and unsupported relations.',
                      'A flag may be a valid paraphrase/normalization; no flag does not mean factual correctness.']}


def display_policy(generated_summary,units):
    check=inspect_generated(generated_summary,units)
    meaningful=[u for u in units if not is_social_only(u.text)] or units
    return {'generated_summary':generated_summary,'display_summary':'\n'.join('• '+u.text for u in meaningful),
        'display_kind':'source_extract_pending_human_review','requires_human_review':True,
        'generation_promoted_automatically':False,'grounding_check':check,
        'notice':'Source extraction is traceable but may still include outdated or conflicting decisions.'}
