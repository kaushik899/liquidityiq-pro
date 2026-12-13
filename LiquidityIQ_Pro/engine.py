"""Independent research model. Money in native currency millions; rates in percent."""
from copy import deepcopy
from math import isfinite
from decimal import Decimal as D
from scipy.optimize import linprog
import numpy as np

DAYS=(1,7,30,90,180,365)
CURRENCIES=('GBP','EUR','USD')
# id, name, issuer, type, earliest availability (calendar days), duration, credit category, cap%, illustrative gross yield%, fee bp
CATALOG=[('cash','Bank deposit','Bank A','Deposit',0,0,1,35,3.00,0),('gov','Government MMF','Manager B','MMF',1,.07,0,45,3.55,12),('prime','Prime MMF','Manager C','MMF',1,.12,1,30,3.86,15),('bill30','30-day sovereign bill','Sovereign','Bill',30,30/365,0,40,3.74,2),('bill90','90-day sovereign bill','Sovereign','Bill',90,90/365,0,40,3.95,2),('cp','180-day commercial paper','Issuer D','CP',180,180/365,1,20,4.35,5),('ultra','Ultra-short bond fund','Manager E','Bond fund',2,.65,1,20,4.25,22),('sma','Illustrative 90-day separate account sleeve','Manager F','SMA',90,.22,1,25,4.10,18)]
# Stress proceeds (factor applied to principal, not forecast loss); conservative demo assumptions.
SCENARIOS={
 'base':{'label':'Base / timely settlement','delay':{},'haircut':{},'early':False},
 'redemption':{'label':'Fund settlement delay + early cash call','delay':{'gov':2,'prime':7,'ultra':7},'haircut':{'gov':.001,'prime':.005,'ultra':.015},'early':True},
 'credit':{'label':'Credit spread / principal haircut','delay':{'prime':2,'cp':7,'ultra':3,'sma':2},'haircut':{'cash':.002,'prime':.01,'cp':.025,'ultra':.03,'sma':.015},'early':False},
 'outage':{'label':'Bank A unavailable for 7 days','delay':{'cash':7},'haircut':{},'early':False},
}
SOURCES={'ROLE':'https://morganstanley.tal.net/vx/lang-en-GB/mobile-0/brand-2/user-3231303/candidate/so/pm/1/pl/1/opp/22345-2027-Investment-Management-Off-cycle-Internship-Liquidity-London/en-GB','PRODUCTS':'https://www.morganstanley.com/im/en-lu/institutional-investor/capabilities/liquidity.html','UK':'https://www.morganstanley.com/im/en-gb/institutional-investor/campaigns/liquidity.html','DEMO':'Synthetic assumptions included in scenario.json; no live quotes.'}

def products(ccy):
    shift={'GBP':0,'EUR':-1.10,'USD':.35}[ccy]
    return [dict(id=i,name=n,issuer=iss,type=t,days=d,duration=dur,credit=cr,cap=cap,gross_yield=round(y+shift,4),fee_bp=fee,net_yield=round(y+shift-fee/100,4)) for i,n,iss,t,d,dur,cr,cap,y,fee in CATALOG]

def default_case():
    return {'client':'Aster Industrial Group (fictional)','as_of':'2026-12-07','data_status':'SYNTHETIC','policy':{'issuer_cap':45,'credit_cap':50,'max_duration':.35},'robust':True,'currency_cases':[
      {'currency':c,'cash':cash,'reserve':cash*.08,'due':[cash*x for x in [.12,.06,.12,.16,.12,.16]],'fx_to_gbp':fx,'products':products(c)} for c,cash,fx in [('GBP',100,1),('EUR',60,.86),('USD',45,.78)]]}

def number(v,name,lo,hi):
    if isinstance(v,bool): raise ValueError(f'{name}: must be numeric')
    try: v=float(v)
    except (ValueError,TypeError): raise ValueError(f'{name}: must be numeric')
    if not isfinite(v) or not lo<=v<=hi: raise ValueError(f'{name}: outside allowed bounds [{lo}, {hi}]')
    return v

def validate(raw):
    if not isinstance(raw,dict): raise ValueError('Scenario must be an object')
    s=deepcopy(raw)
    if s.get('data_status')!='SYNTHETIC': raise ValueError('Only synthetic data permitted in this prototype')
    from datetime import date
    try: date.fromisoformat(s['as_of'])
    except (KeyError,ValueError,TypeError): raise ValueError('Use an ISO scenario date')
    if not isinstance(s.get('client'),str) or not 1<=len(s['client'])<=100: raise ValueError('Provide a short fictional client name')
    if not isinstance(s.get('robust'),bool): raise ValueError('robust must be true or false')
    p=s.get('policy',{}); s['policy']={k:number(p.get(k),k,0 if k!='issuer_cap' else 1,100 if k!='max_duration' else 5) for k in ('issuer_cap','credit_cap','max_duration')}
    cs=s.get('currency_cases');
    if not isinstance(cs,list) or not 1<=len(cs)<=3: raise ValueError('Use one to three currency cases')
    seen=set()
    for c in cs:
        cur=c.get('currency')
        if cur not in CURRENCIES or cur in seen: raise ValueError('Invalid or duplicate currency')
        seen.add(cur)
        c['cash']=number(c.get('cash'),'cash',.01,1000000); c['reserve']=number(c.get('reserve'),'reserve',0,c['cash']); c['fx_to_gbp']=number(c.get('fx_to_gbp'),'FX',.0001,10000)
        if cur=='GBP' and c['fx_to_gbp']!=1: raise ValueError('GBP translation rate must be 1')
        if not isinstance(c.get('due'),list) or len(c['due'])!=len(DAYS): raise ValueError('Six incremental cash obligations required')
        c['due']=[number(v,'obligation',0,c['cash']) for v in c['due']]
        if sum(c['due'])+c['reserve']>c['cash']+1e-8: raise ValueError(f'{cur}: obligations plus reserve exceed cash')
        pp=c.get('products'); template={p['id']:p for p in products(cur)}
        if not isinstance(pp,list) or len(pp)!=len(template) or {p.get('id') for p in pp}!=set(template): raise ValueError('Use all eight catalog products exactly once')
        # Only editable numeric product fields; operational and credit classifications fixed.
        for i,p in enumerate(pp):
            base=template[p['id']]; base['gross_yield']=number(p.get('gross_yield'),'gross yield',-10,30);base['fee_bp']=number(p.get('fee_bp'),'fees',0,1000);base['cap']=number(p.get('cap'),'product cap',0,100);base['net_yield']=base['gross_yield']-base['fee_bp']/100;pp[i]=base
    return s

def obligations(c,scenario):
    due=list(c['due'])
    if SCENARIOS[scenario]['early']:
        move=min(due[2],.04*c['cash']);due[2]-=move;due[1]+=move
    return np.cumsum(due)

def availability(p,day,scenario):
    st=SCENARIOS[scenario]
    return (1-st['haircut'].get(p['id'],0)) if p['days']+st['delay'].get(p['id'],0)<=day else 0.

def constraints(c,policy,robust):
    pp=c['products']; rows=[]; rhs=[]
    for scenario in SCENARIOS if robust else ['base']:
        for day,owed in zip(DAYS,obligations(c,scenario)):
            rows.append([-availability(p,day,scenario) for p in pp]);rhs.append(-float(owed+c['reserve']))
    for issuer in sorted({p['issuer'] for p in pp}):
        rows.append([int(p['issuer']==issuer) for p in pp]);rhs.append(c['cash']*policy['issuer_cap']/100)
    rows += [[p['credit'] for p in pp],[p['duration'] for p in pp]];rhs += [c['cash']*policy['credit_cap']/100,c['cash']*policy['max_duration']]
    return rows,rhs

def check(c,policy,x,robust):
    """Recompute from inputs using Decimal and scalar loops, not solver constraint matrix."""
    pp=c['products']; vals=[D(str(v)) for v in x];cash=D(str(c['cash']));tol=max(D('0.0000001'),cash*D('0.00000001')); rows=[]
    def add(name,actual,limit,op):
        actual,limit=D(str(actual)),D(str(limit)); slack=limit-actual if op=='<=' else actual-limit if op=='>=' else -abs(actual-limit)
        rows.append(dict(name=name,actual=float(actual),limit=float(limit),op=op,pass_=slack>=-tol,slack=float(slack)))
    add('Budget',sum(vals),cash,'=')
    for p,v in zip(pp,vals):
        add(p['id']+' non-negative',v,0,'>=');add(p['id']+' cap',v,cash*D(str(p['cap']))/100,'<=')
    for iss in sorted({p['issuer'] for p in pp}):add(iss+' concentration',sum(v for p,v in zip(pp,vals) if p['issuer']==iss),cash*D(str(policy['issuer_cap']))/100,'<=')
    add('Credit category cap',sum(v for p,v in zip(pp,vals) if p['credit']),cash*D(str(policy['credit_cap']))/100,'<=')
    add('Dollar duration (native millions × years)',sum(v*D(str(p['duration'])) for p,v in zip(pp,vals)),cash*D(str(policy['max_duration'])),'<=')
    coverage=[]
    for key,st in SCENARIOS.items():
        dues=[D(str(v)) for v in c['due']]
        if st['early']:
            move=min(dues[2],cash*D('.04'));dues[2]-=move;dues[1]+=move
        for i,day in enumerate(DAYS):
            required=sum(dues[:i+1])+D(str(c['reserve']))
            available=sum(v*(1-D(str(st['haircut'].get(p['id'],0)))) for p,v in zip(pp,vals) if p['days']+st['delay'].get(p['id'],0)<=day)
            coverage.append(dict(scenario=key,day=day,available=float(available),required=float(required),headroom=float(available-required),pass_=available+tol>=required))
            if key=='base' or robust:add(f'{key} day {day} coverage',available,required,'>=')
    return rows,coverage

def optimise(c,policy,robust):
    pp=c['products']; rows,rhs=constraints(c,policy,robust);cash=c['cash']; y=np.array([p['net_yield']/100 for p in pp]);
    result=linprog(-y,A_ub=rows,b_ub=rhs,A_eq=[np.ones(len(pp))],b_eq=[cash],bounds=[(0,cash*p['cap']/100) for p in pp],method='highs')
    if not result.success: raise ValueError(f"{c['currency']}: no feasible allocation under {'stress' if robust else 'base'} limits; revise cash needs or policy with authorised review. No automatic relaxation.")
    x=np.maximum(result.x,0); checks,cov=check(c,policy,x,robust)
    if not all(r['pass_'] for r in checks): raise RuntimeError('Independent policy verification failed')
    income=float(x@y); duration=sum(p['duration']*v for p,v in zip(pp,x))/cash
    return dict(currency=c['currency'],cash=cash,fx=c['fx_to_gbp'],income=income,yield_pct=100*income/cash,duration=float(duration),credit_pct=float(100*sum(p['credit']*v for p,v in zip(pp,x))/cash),allocation=[dict(p,amount=float(v),weight=100*float(v)/cash) for p,v in zip(pp,x)],checks=checks,coverage=cov,rate_shocks=[{'bp':b,'pnl':float(-duration*cash*b/10000)} for b in (-100,-50,50,100)],stress_failures=sum(not q['pass_'] for q in cov))

def run(raw):
    s=validate(raw); rr=[]
    for c in s['currency_cases']:
        base=optimise(c,s['policy'],False); selected=optimise(c,s['policy'],True) if s['robust'] else base
        selected['baseline']={'income':base['income'],'yield_pct':base['yield_pct'],'stress_failures':base['stress_failures']}; rr.append(selected)
    total=sum(r['cash']*r['fx'] for r in rr);income=sum(r['income']*r['fx'] for r in rr);base=sum(r['baseline']['income']*r['fx'] for r in rr)
    return {'scenario':s,'currencies':rr,'summary':{'cash_gbp':total,'income_gbp':income,'yield_pct':100*income/total,'baseline_income_gbp':base,'resilience_cost_gbp':base-income,'checks':sum(len(r['checks']) for r in rr),'stress_failures':sum(r['stress_failures'] for r in rr),'baseline_stress_failures':sum(r['baseline']['stress_failures'] for r in rr),'rate_up_100_pnl_gbp':sum(r['rate_shocks'][-1]['pnl']*r['fx'] for r in rr)},'assumptions':['Native currency obligations cannot be funded by another currency. FX only translates reporting totals.','Yield is an annualised net-of-modelled-fees starting run-rate, not realised performance. No reinvestment, taxes or future rates modelled.','Cumulative proceeds assume liquidation at modeled earliest availability; no intraday calendars, settlement cutoffs or second-round effects.','Scenario haircuts and delays are synthetic, not calibrated risk forecasts. Rate sensitivity is separate first-order mark-to-market approximation.','Credit category and issuer caps are illustrative policy controls, not regulation or a fund look-through. SMA is a simplified sleeve.']}
