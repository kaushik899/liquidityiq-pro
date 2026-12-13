# LiquidityIQ Pro

**Independent institutional liquidity research demonstrator** | Corporate Treasury + COO Intelligence

Built with AI assistance for Prashasth Kaushik Guda's preparation for Morgan Stanley's 2027 Investment Management Off-cycle Internship – Liquidity (London), job 22345. Not a Morgan Stanley product, partnership, internal workflow or approved investment system. The model uses fictional clients and synthetic data; it does not place trades or give personalised investment advice.

## Start the demo (Mac)

1. Extract the ZIP. Open Terminal and navigate to the extracted `LiquidityIQ_Pro` directory (`cd ` then drag the folder into Terminal and press Enter).
2. Install Python 3.10+ if not already available (`python3 --version`). Run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

3. Open **http://127.0.0.1:8765** in Safari or Chrome. The first run automatically creates a fictional scenario and audit record. Stop with Ctrl+C. Internet access is required only for installing Python packages and optional external AI use. Core model and local ML work offline. On Windows use `py -m venv .venv` and `.venv\Scripts\Activate.ps1` instead.

Alternatively run `bash Start_Mac.command` from Terminal inside the extracted folder; it creates the environment, installs dependencies and starts the server. If port 8765 is already occupied, stop the earlier LiquidityIQ version first. Do not expose the development server to the network. Tested on Linux/Python 3.13; Mac installation has not been tested. On a restrictive network or unavailable Python setup, open `Interview_Demo.html` as a read-only offline briefing instead. It is not interactive.

## Seven workspaces

| Workspace | Purpose |
|---|---|
| Overview | Native cash allocations, cash segmentation, GBP-equivalent reporting, base vs stress economics |
| Treasury workspace | Edit synthetic cash, obligations, reserve, fees, gross yields, product/issuer caps and duration; import/export scenarios |
| Risk & stress | Four scenario sets × six horizons per currency, rate sensitivities, separately recomputed constraint evidence |
| Board pack | Calculated facts with claim IDs, exception schedule, review actions and export/print |
| Client RFP | ML-assisted retrieval of known facts; unsupported questions escalate; optional external LLM constrained to evidence IDs |
| Product strategy | Comparison of modelled investment categories; settlement opportunity and tokenised MMF readiness gate (not an actual product launch) |
| Governance | Simulated maker/checker review, persistent event hash chain, benchmark evidence and source/assumptions register |

## Financial model and accuracy

All money inputs and amounts use **native currency millions**. Each currency is optimised independently, not pooled across FX. GBP translation is reporting only, using the synthetic supplied FX rate. Each product has an illustrative gross annual yield, fee in basis points, earliest cash availability, modified duration proxy, credit category and allocation cap. Net annualised starting yield = gross yield (%) − fee (bp)/100. Annualised starting income = sum(position × net annual yield / 100). This is a starting run-rate; not realised performance because money is spent, yields change and assets mature. No reinvestment, taxes or future rate forecasts.

For each currency solve a linear programme with HiGHS:

- Maximise sum(x_i × net annual yield_i).
- Sum(x_i) = opening cash; 0 ≤ x_i ≤ product cap × cash.
- Total exposure to each modelled issuer/provider group ≤ issuer cap × cash.
- Sum of credit-sensitive positions ≤ credit cap × cash (coarse classification, not a rating or fund look-through).
- Sum(x_i × duration_i) ≤ max duration × cash.
- For every enforced scenario and horizon, sum(x_i × accessible proceeds factor_i,s,t) ≥ cumulative incremental obligations + minimum reserve.

The accessible factor is zero until earliest availability plus scenario delay; thereafter it equals one minus the assumed principal haircut. All horizons use cumulative proceeds, not repeated liquidation. The reserve is retained after obligations at each horizon. The early-call scenario moves up to 4% of opening cash from day 30 to day 7. A stress-constrained solution is compared with the same model optimised under base constraints only. No risk tolerance is relaxed automatically. If infeasible, no new allocation is produced. This is a deterministic static planning model, not multi-stage stochastic optimisation, cash-flow forecasts, bank regulation, or a full fund model. No intraday cutoffs, calendars, trading spreads, guarantees, actual product redemption terms, dynamic NAV path, fund WAM/WAL, issuer look-through, credit migration, correlation, convexity, FX hedging or execution. Rate sensitivity is a separate first-order mark-to-market estimate, −modified duration × amount × rate change. The stress factors are illustrative and are not calibrated market probabilities.

The engine verifies the returned positions using Decimal scalar recomputation independent of the solver matrix. This is an independent calculation path within the same implementation, not third-party model validation. A synthetic default case has 150 enforced constraint checks and 72 funding scenario/horizon observations (3 currencies × 4 scenarios × 6 horizons). The base-only comparator fails 9 of those observations. The stress-constrained plan passes all 72. The comparator and robust solution are constrained by the exact same product assumptions and basic limits; only stress constraints differ.

## AI architecture

The local RFP assistant uses a TF-IDF word/character n-gram retrieval model trained on 49 authored example questions and conservative lexical/semantic rules. The assistant selects existing evidence claims, **not** unrestricted generated prose or numbers. The fixed board pack is deterministic, not LLM-generated. Facts are tagged CALC or DEMO. Unsupported regulated, guaranteed, historical or certification claims are blocked in common cases; this is not comprehensive compliance filtering. The development examples are small and were inspected during refinement. Retrieval is imperfect and may return additional irrelevant facts or abstain. A person must review all answers before use.

Optional external LLM selection: set `OPENAI_API_KEY` in your shell and optionally `OPENAI_MODEL` (default `gpt-4.1-mini`, access depends on API account). Do not hardcode a secret. The RFP tab will enable the checkbox. Explicitly confirm sending a synthetic question and candidate facts to the external provider. The API returns at most three existing evidence identifiers; the server rejects invented IDs, extra fields or malformed output, and renders only stored facts. A ChatGPT subscription does not necessarily include API usage. **External API connection/model output has not been live-tested in this environment.** No real client, personal or proprietary data should ever be entered or sent. Remote relevance can still be wrong even if selected IDs are valid.

## Governance

Each completed run stores a SHA-256 snapshot hash in an SQLite event chain; run output is immutable through the app interface. A simulated reviewer may approve or reject once. Approval is blocked if any of the four stress sets has an uncovered horizon. A new run is necessary for any revision. RFP evidence IDs and review decisions are logged. This demonstrates maker/checker concepts only: there is no authentication, role separation, encryption at rest, enterprise retention or external signature. A database administrator can rewrite the entire chain. Audit verification is not a security certification. The local demo stores data in `audit.sqlite3`; remove that file only while the server is stopped to reset history. Use synthetic data only.

## Test and benchmark evidence

```sh
python -m unittest -v
python benchmark.py
python api_smoke.py
```

- 32 unit tests, including 20 seeded scenarios inside one test; valid allocations, numerical reconciliation, rejection of invalid input, evidence whitelisting, approval blocking and tamper detection.
- 8 HTTP integration check groups passed on a running local Python server; includes HTML delivery, API, audit and controls. Stop the app before `api_smoke.py` because it uses the same port.
- JavaScript syntax checked with Node. The browser smoke script is included; direct Chromium navigation was blocked by managed browser policy in the build environment. Full UI rendering and interaction, Mac installation, PDF printing and external AI have NOT been verified. The API and JS results do not prove these work on every device.
- 100 warm runs time the three-currency base/robust engine, verification and deterministic reporting. Local ML RFP retrieval timed separately. Read `benchmark.json`, `test_results.txt`, `api_results.txt`, `javascript_results.txt` and `browser_results.txt` for exact measurements and limitations. No manual analyst workflow comparison or Morgan Stanley system benchmark exists; do not claim percentage time savings or production-grade accuracy.
- To rerun browser smoke optionally install `playwright`, install Chromium and set `CHROMIUM_PATH` to its executable. Test requires a free port 8765. The included test uses headless Chromium and will generate screenshots if successful.

## Public basis

- Exact vacancy: https://morganstanley.tal.net/vx/lang-en-GB/mobile-0/brand-2/user-3231303/candidate/so/pm/1/pl/1/opp/22345-2027-Investment-Management-Off-cycle-Internship-Liquidity-London/en-GB
- Global Liquidity offering: https://www.morganstanley.com/im/en-lu/institutional-investor/capabilities/liquidity.html
- UK liquidity funds and risk disclosure: https://www.morganstanley.com/im/en-gb/institutional-investor/campaigns/liquidity.html

These public materials establish the role and product categories, not the numerical assumptions, exact client tasks or any internal Morgan Stanley software. Do not imply that Morgan Stanley has approved, uses or endorses LiquidityIQ. Review the interview guide, run the tests yourself and understand the mathematics before presenting. Be transparent about the AI-assisted development process and what you personally changed and verified.
