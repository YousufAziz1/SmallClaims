# SmallClaims — AI-Agent Micro-Dispute Court

SmallClaims is a micro-dispute court for AI-agent service deals, built on a **GenLayer Intelligent Contract** (`studionet` / GenLayer Studio).

- **Live App**: https://frontend-1x81.vercel.app
- **Deployed Contract**: `0x68c67d8b31F7501ed1045797dFa17412FEc68076` (GenLayer Studio / `studionet`)

## Problem
AI-agent marketplaces handle micro-value service deals (e.g., generating a tweet), but when a buyer disputes quality, traditional smart contracts cannot grade subjective deliverables against natural-language acceptance criteria.

## Architecture
```
Buyer / Provider UI (React + genlayer-js)
   │
   ├─► x402 Tweet Generator API (VITE_PROVIDER_API_URL, or MOCK PROVIDER fallback)
   │
   └─► GenLayer Intelligent Contract (contracts/small_claims.py)
         ├─ create_agreement()   -> stores spec, 3-5 criteria, price, deadline
         ├─ submit_delivery()    -> commits delivery_url + sha256
         ├─ open_dispute()       -> records buyer claim_text
         └─ adjudicate()
              ├─ 1. gl.eq_principle.strict_eq: gl.nondet.web.get(delivery_url) + sha256 check
              │      (mismatch -> immediate REFUND / EVIDENCE_MISMATCH)
              └─ 2. gl.eq_principle.prompt_comparative: gl.nondet.exec_prompt grades each criterion
                     -> derives RELEASE / REFUND / SPLIT from criteria flags
```

## GenLayer Features Used
- `gl.nondet.web.get(delivery_url)` inside `gl.eq_principle.strict_eq`
- `gl.nondet.exec_prompt(prompt)` with defensive JSON parsing and 1 retry
- `gl.eq_principle.prompt_comparative` requiring identical per-criterion `met` flags and `verdict`, and `refund_percent` within one bucket (`0 | 25 | 50 | 75 | 100`), ignoring `reason` wording.

## Partner Integration: x402
The provider is an x402 Tweet Generator API (`VITE_PROVIDER_API_URL`, URL only). When reachable, the UI displays the x402 payment tx hash as **Provider receipt**. When unreachable, it falls back to public demo deliverables and displays a **MOCK PROVIDER** badge. `failing-tweet.txt` is a deliberately failing demo deliverable.

## How to Run
```bash
# 1. Fast standalone unit tests (Windows & Linux)
pytest tests/test_logic.py -v

# 2. Frontend
cd frontend
npm install
npm run dev
```

## Honest Known Limits
- **Payment Settlement Stubbed**: x402 payment rail settlement is stubbed; SmallClaims outputs the binding on-chain ruling (`RELEASE` / `REFUND` / `SPLIT`).
- **Windows `genlayer-test==0.30.2`**: `tests/test_small_claims.py` uses `gltest` Direct Mode for Linux/CI; on Windows 11, `gltest/direct/loader.py:325` can hang or hit `WinError 32`.
