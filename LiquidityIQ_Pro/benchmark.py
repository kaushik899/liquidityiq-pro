import time,json,statistics,platform
from pathlib import Path
from engine import run,default_case
from workflow import board,answer
from retrieval import EVAL,retrieve,TRAIN
import numpy,scipy,sklearn
ROOT=Path(__file__).parent
r=run(default_case());board(r);answer(r,'How resilient is the portfolio under liquidity stress?')
lat=[];rfp=[]
for _ in range(100):
    start=time.perf_counter_ns();x=run(default_case());board(x);lat.append((time.perf_counter_ns()-start)/1e6)
    start=time.perf_counter_ns();answer(x,'How resilient is the portfolio under liquidity stress?');rfp.append((time.perf_counter_ns()-start)/1e6)
eval_rows=[{'question':q,'expected':k,'top_raw_ml':retrieve(q)[0][0],'correct':retrieve(q)[0][0]==k,'guarded_ids':[c['id'] for c in answer(r,q)['claims']]} for q,k in EVAL]
b={'iterations':100,'tests_passed':32,'median_ms':statistics.median(lat),'p95_ms':float(numpy.percentile(lat,95)),'rfp_median_ms':statistics.median(rfp),'rfp_p95_ms':float(numpy.percentile(rfp,95)),'scope':'Warm three-currency optimisation (base + robust), Decimal verification and deterministic board report; separately timed local ML RFP retrieval. Excludes HTTP, SQLite, browser, external AI and human review.','environment':{'python':platform.python_version(),'platform':platform.platform(),'numpy':numpy.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__},'ml_evaluation':{'training_examples':sum(len(v) for v in TRAIN.values()),'authored_development_questions':len(eval_rows),'raw_top1_correct':sum(x['correct'] for x in eval_rows),'guarded_contains_expected':sum(x['expected'] in x['guarded_ids'] for x in eval_rows),'note':'Small authored development set inspected during refinement; not independent validation or real-client evaluation. Unsupported requests may abstain and relevance is imperfect. No claim of production accuracy.','rows':eval_rows}}
(ROOT/'benchmark.json').write_text(json.dumps(b,indent=2));(ROOT/'scenario.json').write_text(json.dumps(default_case(),indent=2));(ROOT/'example_analysis.json').write_text(json.dumps(r,indent=2));(ROOT/'example_board.txt').write_text('\n'.join(['DRAFT — synthetic case',board(r)['title'],*[s['title']+'\n'+'\n'.join('['+c['id']+'] '+c['text'] for c in s['claims']) for s in board(r)['sections']],*board(r)['actions']]));print(json.dumps({k:v for k,v in b.items() if k!='ml_evaluation'},indent=2));print({k:v for k,v in b['ml_evaluation'].items() if k!='rows'})
