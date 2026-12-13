# LiquidityIQ Pro | Interview demonstration guide

## The business problem
A corporate treasurer needs money for payroll, tax and other commitments in several currencies. They want income on excess cash, but cannot sacrifice the ability to meet those commitments. A COO needs consistent reporting, product information and governance across the liquidity business. A higher indicative yield is not useful if cash cannot be accessed at the right time. This prototype shows how validated computation and constrained AI can support the analyst, not replace the authorised decision-maker.

## Four-minute demo (rehearse offline first)

1. **0:00–0:40 — Start at Overview.** Explain the fictional GBP 100m, EUR 60m and USD 45m treasury (GBP equivalent 186.7m at illustrative FX). Walk through the annualised yield and operating cash needs. State prominently that no live data or internal MS systems were used.
2. **0:40–1:30 — Risk and stress.** Select GBP. Explain the base-only plan has nine uncovered scenario horizons across currencies. The resilient allocation passes the 72 coverage observations and 150 enforced policy checks, at about £385k less annualised starting income. Show the redemption delay and bank outage scenarios. Explain that this is a synthetic trade-off, not an actual realised loss or client savings.
3. **1:30–2:15 — Board pack and RFP.** Show the fixed evidence-backed report. Ask "How resilient is the portfolio under liquidity stress?" Then ask "What are your regulatory certifications?" Show abstention instead of inventing a certification. Explain local ML retrieval, optional LLM evidence selection, verified IDs and human sign-off.
4. **2:15–3:00 — Governance.** Show a simulated approval. Switch off stress constraints and rerun. Show approval blocked by stress shortfalls. Switch back to robust mode or reset. Explain the chain and the limits of local storage.
5. **3:00–4:00 — Product strategy and next steps.** Compare investment categories, settlement access and net yields. Explain tokenised MMF gates (custody, legal rights, redemption, settlement, reconciliation and resilience). Propose validating one report against authorised internal data and an existing analyst workflow as a pilot. Do not claim to know MS's internal systems or promise savings.

## Questions you must be able to answer

| Interview question | What you should understand and explain |
|---|---|
| Why maximise starting yield rather than forecast actual P&L? | No assumed future rates or reinvestment; a transparent comparison of candidate products at time zero. Limitations as cash is spent. |
| Why prioritise liquidity? | A treasurer has binding obligations. Missing payroll or tax can be far costlier than incremental yield. Stress constraints precede objective maximisation. |
| Why separate currencies? | Cash balances in one currency cannot automatically fund another without FX settlement, market access, hedging and risk. GBP equivalent is only a reporting metric. |
| Why use linear programming? | The objective and fixed scenario constraints are linear. HiGHS solves globally within numerical tolerances. More complex dynamic cash flows require a richer model. |
| What happens when inputs are infeasible? | The solver refuses an allocation; no policy limit is silently relaxed. Escalate to authorised treasury/risk staff. |
| How did you test accuracy? | Separate scalar Decimal calculations check allocations and policy constraints, manually verified income and stress examples, seeded scenario tests, integration checks. No independent regulatory/model validation. |
| Why not give the LLM control over the portfolio? | LLMs can hallucinate figures and cannot guarantee numerical constraint satisfaction. The solver calculates; the evidence assistant retrieves; humans approve. |
| Is it genuinely AI? | Local statistical TF-IDF word/character retrieval ranks relevant evidence; optional external LLM can select evidence IDs. It does not generate arbitrary figures. Board report is deterministic automation, not AI. |
| Does it prevent every hallucination? | No. It blocks novel generated claims by design, but retrieval can select irrelevant or incomplete evidence, and data assumptions may be wrong. Human review remains necessary. |
| How much time would it save us? | Measured computation is fast on synthetic data. No manual baseline, network/API, ingestion or sign-off times measured. Propose a timed, controlled trial. |
| What is the difference between MMF and deposit? | MMF is an investment fund; its NAV, liquidity and credit exposure are not equivalent to a guaranteed deposit. Actual share class, fund rules and redemption terms matter. |
| How would you make it production-ready? | Authorised data ingestion, independent model validation, risk/compliance policy mapping, fund look-through, settlement calendars, RBAC, privacy controls, signed audit events, resilience/DR, pilot testing and owner approval. |
| What did you personally do? | Explain your own contributions truthfully. The first and upgraded versions were AI-assisted. Run the tests, understand the code, make and document your own changes; never claim work you did not perform. |

## Possible CV bullet after personally testing and understanding the project

"Developed an AI-assisted institutional liquidity research prototype covering GBP/EUR/USD cash allocation, stress-tested funding, evidence-linked RFP drafting and board reporting; validated 150 policy constraints on a £186.7m-equivalent synthetic portfolio and documented automated tests and model limitations."

Use this only if it accurately represents your own contributions. Avoid presenting a prototype as a live institutional deployment or claiming an efficiency percentage against Morgan Stanley. No project guarantees a recruitment decision. The interview goal is to demonstrate commercial judgement, numeracy, ownership, technology fluency and honesty.
