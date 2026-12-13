"""HTTP integration tests against a real local server, with an isolated audit DB."""
import json,os,subprocess,tempfile,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).parent
BASE='http://127.0.0.1:8765'
def req(path,payload=None,expected=200):
    q=urllib.request.Request(BASE+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'} if payload is not None else {})
    try:
        with urllib.request.urlopen(q,timeout=10) as r:status=r.status;body=r.read()
    except urllib.error.HTTPError as e:status=e.code;body=e.read()
    assert status==expected,(path,status,body[:300]);return json.loads(body) if path!='/' else body
with tempfile.TemporaryDirectory() as d:
    p=subprocess.Popen(['python','app.py'],cwd=ROOT,env={**os.environ,'LIQUIDITYIQ_DB':str(Path(d)/'audit.db')},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            if p.poll() is not None:raise RuntimeError('Port occupied or server failed')
            try:dflt=req('/api/default');break
            except OSError:time.sleep(.15)
        else:raise RuntimeError('Server startup failed')
        assert b'LiquidityIQ Pro' in req('/');print('PASS: HTML delivery and configuration')
        case=dflt['scenario'];r=req('/api/run',case);rid=r['run_id'];assert r['result']['summary']['checks']==150 and r['result']['summary']['stress_failures']==0;print('PASS: calculation and board report endpoint')
        a=req('/api/rfp',{'run_id':rid,'question':'How resilient is the portfolio under liquidity stress?'});assert any(c['id']=='F03' for c in a['claims']);assert not req('/api/rfp',{'run_id':rid,'question':'What are your regulatory certifications?'})['claims'];print('PASS: supported and unsupported RFP')
        req('/api/rfp',{'run_id':rid,'question':'How resilient is the portfolio under liquidity stress?','remote':True},400);print('PASS: external AI consent guard')
        req('/api/review',{'run_id':rid,'decision':'APPROVED','note':'Synthetic scenario assumptions reviewed'});req('/api/review',{'run_id':rid,'decision':'REJECTED','note':'Duplicate review attempt'},400);print('PASS: review and duplicate review blocked')
        case['robust']=False;r2=req('/api/run',case);assert r2['result']['summary']['stress_failures']==9;req('/api/review',{'run_id':r2['run_id'],'decision':'APPROVED','note':'Unresolved stress shortfall'},400);print('PASS: approval blocked for funding shortfalls')
        case['currency_cases'][0]['due'][0]=100;req('/api/run',case,400);print('PASS: impossible cash obligations rejected')
        h=req('/api/history');assert h['valid'];assert len(h['events'])==5;assert req('/api/benchmark')['iterations']==100;print('PASS: persisted audit chain and benchmark endpoint')
    finally:p.terminate();p.wait(timeout=10)
