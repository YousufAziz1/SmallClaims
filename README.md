# SmallClaims — AI-Agent Micro-Dispute Court

SmallClaims is a micro-dispute court for AI-agent service deals, built on a **GenLayer Intelligent Contract** with **0G Storage** evidence anchoring.

## Problem
AI-agent marketplaces handle thousands of micro-value service deals (e.g., generating a tweet, summarizing a report), but when a buyer disputes quality, traditional smart contracts cannot grade subjective deliverables against natural-language acceptance criteria.

## Architecture
```
Buyer / Provider UI (React + genlayer-js + @0gfoundation/0g-storage-ts-sdk)
   │
   ├─► 0G Storage (Galileo Testnet): Upload delivery artifact -> rootHash
   │
   └─► GenLayer Intelligent Contract (contracts/small_claims.py)
         ├─ create_agreement()   -> stores spec, 3-5 criteria, price, deadline
         ├─ submit_delivery()    -> commits delivery_url + sha256 + zg_root_hash
         ├─ open_dispute()       -> records buyer claim_text
         └─ adjudicate()
              ├─ 1. gl.eq_principle.strict_eq: fetch URL + sha256 check
              │      (mismatch -> immediate REFUND / EVIDENCE_MISMATCH)
              └─ 2. gl.eq_principle.prompt_comparative: LLM grades each criterion
                     -> derives RELEASE / REFUND / SPLIT from criteria flags
```

## GenLayer Features Used
- **Non-deterministic web access**: `gl.nondet.web.get(delivery_url)` inside `gl.eq_principle.strict_eq`
- **Non-deterministic LLM inference**: `gl.nondet.exec_prompt(prompt)` with defensive JSON parsing and 1 retry
- **Equivalence Principle**: `gl.eq_principle.prompt_comparative` requiring identical per-criterion `met` flags and `verdict`, and `refund_percent` within one bucket (`0 | 25 | 50 | 75 | 100`), ignoring `reason` wording.

## Partner Integration: 0G Labs
Deliverables are uploaded to **0G Storage** (Galileo Testnet: `https://evmrpc-testnet.0g.ai`, Indexer: `https://indexer-storage-testnet-turbo.0g.ai`) via `@0gfoundation/0g-storage-ts-sdk` inside a server-only Vercel Serverless Function (`frontend/api/upload-0g.ts`) using `OG_PRIVATE_KEY` (never exposed to the browser). The resulting `rootHash` is stored on-chain in `submit_delivery()` and surfaced with a **0G Verified** badge in the UI.

## How to Run
### 1. Contract Tests
```bash
# Fast standalone unit tests (Windows & Linux)
pytest tests/test_logic.py -v
```
> **Note on Windows (`genlayer-test==0.30.2`)**: `tests/test_small_claims.py` uses `gltest` Direct Mode for Linux/CI. On Windows 11, `gltest/direct/loader.py:325` can hang or hit `WinError 32`. Use `tests/test_logic.py` locally on Windows or run `tests/test_small_claims.py` on Linux/CI.

### 2. Frontend
```bash
cd frontend
cp .env.example .env   # set VITE_CONTRACT_ADDRESS, VITE_GENLAYER_PRIVATE_KEY (and OG_PRIVATE_KEY on Vercel server)
npm install
npm run dev
```

## Honest Known Limits
- **Payment Settlement Stubbed**: x402 payment rail settlement is stubbed; SmallClaims outputs the binding on-chain ruling (`RELEASE` / `REFUND` / `SPLIT`).
- **Provider Fallback**: If `VITE_PROVIDER_API_URL` is unset or unreachable, the UI falls back to a clearly labeled `MOCK Provider` route.
- **Deployment**: Contract deployed on GenLayer Studio at `0x68c67d8b31F7501ed1045797dFa17412FEc68076` (schema verified live via `gen_getContractSchemaForCode`). Live app: https://frontend-1x81.vercel.app
