"""Team-focused analyses built on the core engine (synthetic data only).

Corporate Liquidity team:
  - liquidity_price_curve: what each extra million of day-one cash costs in annual income,
    and the largest day-one promise the plan can keep in every stress scenario.
  - cash_segments: the allocation split into operating, reserve and strategic cash.
COO team:
  - tokenization_study: what a same-day settling (tokenised) government MMF share class
    would be worth, and how much of that value survives if the token rail itself goes down.

Every result is re-solved with the same LP and re-verified by engine.check (Decimal maths).
"""
from contextlib import contextmanager
from copy import deepcopy
import json
import engine
from engine import validate, default_case, optimise, SCENARIOS

SEGMENTS = (('Operating cash', 0, 1), ('Reserve cash', 2, 30), ('Strategic cash', 31, 10**6))


@contextmanager
def scenario_set(changes):
    """Temporarily replace the stress scenarios. Single-threaded research use only."""
    saved = deepcopy(SCENARIOS)
    try:
        SCENARIOS.clear(); SCENARIOS.update(changes)
        yield
    finally:
        SCENARIOS.clear(); SCENARIOS.update(saved)


def _cases():
    s = validate(default_case())
    return s['currency_cases'], s['policy']


def liquidity_price_curve(step=1.0, limit=40.0):
    """Move cash from the day-365 bill to day one, one step at a time, until no plan survives."""
    cases, policy = _cases(); out = []
    for c in cases:
        base = optimise(c, policy, True)['income']; points = [{'extra': 0.0, 'income': base}]
        extra = step
        while extra <= min(limit, c['due'][5]) + 1e-9:
            c2 = deepcopy(c); c2['due'][0] += extra; c2['due'][5] -= extra
            try:
                points.append({'extra': round(extra, 6), 'income': optimise(c2, policy, True)['income']})
            except ValueError:
                break
            extra += step
        # refine the capacity edge to 0.01m by bisection
        lo, hi = points[-1]['extra'], points[-1]['extra'] + step
        if hi <= c['due'][5]:
            for _ in range(20):
                mid = (lo + hi) / 2; c2 = deepcopy(c); c2['due'][0] += mid; c2['due'][5] -= mid
                try: optimise(c2, policy, True); lo = mid
                except ValueError: hi = mid
        cost = [(points[i - 1]['income'] - points[i]['income']) / step for i in range(1, len(points))]
        out.append({'currency': c['currency'], 'fx': c['fx_to_gbp'], 'points': points,
                    'capacity_extra_day1': round(lo, 2),
                    'avg_cost_per_m': sum(cost) / len(cost) if cost else None})
    return out


def cash_segments():
    cases, policy = _cases(); out = []
    for c in cases:
        r = optimise(c, policy, True); seg = []
        for name, lo, hi in SEGMENTS:
            amt = sum(a['amount'] for a in r['allocation'] if lo <= a['days'] <= hi)
            seg.append({'segment': name, 'amount': amt, 'share': 100 * amt / c['cash']})
        out.append({'currency': c['currency'], 'segments': seg})
    return out


def tokenization_study():
    """Hypothetical: the government MMF settles same day even in the fund-delay stress."""
    cases, policy = _cases()
    tok = deepcopy(SCENARIOS); tok['redemption']['delay'].pop('gov', None)
    rail = deepcopy(tok)
    rail['token_outage'] = {'label': 'Token rail unavailable for 2 days', 'delay': {'gov': 2}, 'haircut': {}, 'early': False}
    rows = []
    for c in cases:
        now = optimise(c, policy, True)
        with scenario_set(tok): t = optimise(c, policy, True)
        with scenario_set(rail): r = optimise(c, policy, True)
        rows.append({'currency': c['currency'], 'fx': c['fx_to_gbp'], 'income_today': now['income'],
                     'income_tokenised': t['income'], 'income_with_rail_risk': r['income'],
                     'deposit_today': next(a['amount'] for a in now['allocation'] if a['id'] == 'cash'),
                     'deposit_tokenised': next(a['amount'] for a in t['allocation'] if a['id'] == 'cash'),
                     'stress_failures': [t['stress_failures'], r['stress_failures']]})
    gbp = lambda k: sum(x[k] * x['fx'] for x in rows)
    return {'rows': rows, 'gain_gbp': gbp('income_tokenised') - gbp('income_today'),
            'gain_with_rail_risk_gbp': gbp('income_with_rail_risk') - gbp('income_today'),
            'assumptions': ['Tokenised share class keeps the same yield, fee, issuer and caps as the government MMF.',
                            'Only the fund settlement delay is removed; haircuts and all other scenarios are unchanged.',
                            'Rail risk adds one scenario: the token rail is unavailable for 2 days.',
                            'Hypothetical study on synthetic data; not a view on any real product or regulation.']}


def run_all():
    return {'price_of_liquidity': liquidity_price_curve(), 'segments': cash_segments(), 'tokenisation': tokenization_study()}


if __name__ == '__main__':
    with open('extensions_results.json', 'w') as f:
        json.dump(run_all(), f, indent=1)
    print(json.dumps(run_all(), indent=1)[:3000])
