# SmallClaims — AI-Agent Micro-Dispute Court

SmallClaims is a micro-dispute court for AI-agent service deals, built on a **GenLayer Intelligent Contract** (`studionet` / GenLayer Studio).

- **Live App**: https://frontend-1x81.vercel.app
- **Deployed Contract**: `0x6BCB9c2ECae6e9E36AEbc757A50033F33897E348` (GenLayer Studio / `studionet`)

## Problem
AI-agent marketplaces handle micro-value service deals (e.g., generating a tweet), but when a buyer disputes quality, traditional smart contracts cannot grade subjective deliverables against natural-language acceptance criteria.

## Architecture
```
Buyer / Provider UI (React + genlayer-js)
   │
   ├─► x402 Tweet Generator API (VITE_PROVIDER_API_URL, or MOCK PROVIDER fallback)
   │
   └─► GenLayer Intelligent Contract (contracts/small_claims.py)
         ├─ create_agreement()   -> authenticated buyer only; stores spec, 3-5 criteria,
         │                          price, deadline, and a terms_hash binding those terms
         ├─ accept_agreement()   -> named provider only; must present the exact terms_hash
         ├─ submit_delivery()    -> named provider only, after acceptance; the contract
         │                          fetches the URL under strict_eq, rejects empty or
         │                          >4,000-byte content before commitment, and commits
         │                          the SHA-256 of the exact bytes served
         ├─ open_dispute()       -> authenticated buyer only; records claim_text
         └─ adjudicate()
              ├─ 1. gl.eq_principle.strict_eq: gl.nondet.web.get(delivery_url) + sha256 check
              │      (mismatch -> immediate REFUND / EVIDENCE_MISMATCH)
              └─ 2. gl.eq_principle.prompt_comparative: gl.nondet.exec_prompt grades each criterion
                     -> derives RELEASE / REFUND / SPLIT from criteria flags
```

## GenLayer Features Used
- `gl.nondet.web.get(delivery_url)` inside `gl.eq_principle.strict_eq`
- `gl.nondet.exec_prompt(prompt)` with defensive JSON parsing and 1 retry
- `gl.eq_principle.prompt_comparative` requiring identical per-criterion `met` flags, `verdict`, and exact `refund_percent` (`0 | 25 | 50 | 75 | 100`), ignoring `reason` wording. Criterion IDs must be complete and unique (`0..N-1`), and verdict/refund consistency (all met -> RELEASE/0, none met -> REFUND/100, some met -> SPLIT/25|50|75) is enforced in contract code, not trusted from the model.
- Party authentication: `create_agreement` requires the caller to be the named buyer; only the named provider can `accept_agreement(terms_hash)` and `submit_delivery`; only the buyer can `open_dispute`. The frontend holds two persistent browser-local demo party wallets (buyer and provider, Studionet test GEN only) so each action is signed by the authorized party.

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
