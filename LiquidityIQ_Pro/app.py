from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json,os
from engine import run,default_case,SOURCES
from workflow import Audit,board,answer,evidence
ROOT=Path(__file__).resolve().parent
AUDIT=Audit(os.getenv('LIQUIDITYIQ_DB',str(ROOT/'audit.sqlite3')))
class Handler(BaseHTTPRequestHandler):
    def send(self,obj,status=200,content_type='application/json'):
        raw=json.dumps(obj,allow_nan=False).encode() if content_type=='application/json' else obj
        self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.path=='/':return self.send((ROOT/'index.html').read_bytes(),content_type='text/html; charset=utf-8')
        if self.path=='/api/default':return self.send({'scenario':default_case(),'sources':SOURCES,'ai_available':bool(os.getenv('OPENAI_API_KEY'))})
        if self.path=='/api/history':return self.send(AUDIT.history())
        if self.path=='/api/benchmark':return self.send(json.loads((ROOT/'benchmark.json').read_text()))
        self.send({'error':'Not found'},404)
    def do_POST(self):
        try:
            if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765','http://localhost:8765'):raise ValueError('Origin not permitted')
            n=int(self.headers.get('Content-Length',0));
            if not 0<n<=200000 or self.headers.get_content_type()!='application/json':raise ValueError('Invalid request')
            p=json.loads(self.rfile.read(n));
            if not isinstance(p,dict):raise ValueError('Invalid JSON object')
            if self.path=='/api/run':
                result=run(p);rid=AUDIT.create(result);return self.send({'run_id':rid,'result':result,'board':board(result),'evidence':evidence(result)})
            if self.path=='/api/rfp':
                remote=p.get('remote') is True
                if remote and p.get('consent') is not True:raise ValueError('Explicit consent required for sending synthetic evidence to external AI')
                r=AUDIT.get(p.get('run_id'));a=answer(r,p.get('question'),remote);AUDIT.append('RFP',{'run_id':p['run_id'],'method':a['method'],'ids':[q['id'] for q in a['claims']],'status':a['status']});return self.send(a)
            if self.path=='/api/review':return self.send({'hash':AUDIT.review(p.get('run_id'),p.get('decision'),p.get('note'))})
            self.send({'error':'Not found'},404)
        except (ValueError,TypeError,KeyError,AttributeError) as e:self.send({'error':str(e)},400)
        except Exception as e:self.send({'error':f'Operation failed ({type(e).__name__}). Check terminal or API configuration.'},500)
if __name__=='__main__':
    print('LiquidityIQ Pro | http://127.0.0.1:8765 | synthetic data only');ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
