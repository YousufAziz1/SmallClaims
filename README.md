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

## Corrected-Flow Evidence (Studionet, 2026-12-15)

Agreement `evidence-mxnrpto0` on corrected contract `0x6BCB9c2ECae6e9E36AEbc757A50033F33897E348`,
run with three distinct wallets — buyer `0x8e8A7C39889d71c853007Fd3398D45c6De2F77aC`,
provider `0x44bbFaC6607B8f789FCd51B8ca2e147527a2f10C`, unrelated third party `0xe1359368Dae1c235973830e3dF250e8d62a1B39E`.
Committed delivery SHA-256 `90c4af81bd2858bbbc47545d91213c9e3f0a42f0fb06d2d584749cca89bb9d37` (161 bytes)
matches the exact bytes served at the delivery URL.

| Step | Execution | Transaction |
|---|---|---|
| Buyer creates agreement (terms_hash bound) | `FINISHED_WITH_RETURN` | [0xbcb37d3e…](https://explorer-studio.genlayer.com/tx/0xbcb37d3ea9193a3333a5273cb3f120b06713234fefdab7e36b6aa7e80049dac4) |
| Third party accept_agreement -> rejected | `FINISHED_WITH_ERROR` | [0x17c397fe…](https://explorer-studio.genlayer.com/tx/0x17c397fe89283c57117f96e8305303e6a7e5c0f719193c2e5c4c891aeea6d3a6) |
| Provider accept with wrong terms_hash -> rejected | `FINISHED_WITH_ERROR` | [0x2ebf5a93…](https://explorer-studio.genlayer.com/tx/0x2ebf5a93754a8d1b8d42ca7fbba267babd151ca65b37ae179bc252b29f04d48a) |
| Named provider accepts exact terms_hash | `FINISHED_WITH_RETURN` | [0x6a203241…](https://explorer-studio.genlayer.com/tx/0x6a203241d93ed518e62c6b4bf94d29fb7574b76e8dc030f006f2fa36f21ffb5e) |
| Third party submit_delivery -> rejected | `FINISHED_WITH_ERROR` | [0x98ee05d1…](https://explorer-studio.genlayer.com/tx/0x98ee05d1ce7a337d7711ff4f1b43580f1f151d0c2dcfcc1d1dc498194b7620e7) |
| Provider submits >4,000-byte artifact -> rejected before commitment (status stayed OPEN, no delivery committed) | `FINISHED_WITH_ERROR` | [0x051a2cf9…](https://explorer-studio.genlayer.com/tx/0x051a2cf93d310411b93aaa96bdf29e2d3938d8d883222e000bcfba4a96466c54) |
| Provider submits delivery; contract commits SHA-256 of exact bytes served (161 bytes) | `FINISHED_WITH_RETURN` | [0x4ce7f1f3…](https://explorer-studio.genlayer.com/tx/0x4ce7f1f3ed9f76131f84ac46b3dc55bffb0f8e68e488fa16d2cb98a69d4d74e6) |
| Provider open_dispute -> rejected | `FINISHED_WITH_ERROR` | [0x8377870e…](https://explorer-studio.genlayer.com/tx/0x8377870eb6c5b74fa2776aae82c5680877a411972446544bf188521f53e1bee9) |
| Buyer opens dispute | `FINISHED_WITH_RETURN` | [0x429efa59…](https://explorer-studio.genlayer.com/tx/0x429efa595ac92e8674c0796fc5a87b0eb4cec37986d39fb3640b957d76b86c55) |
| adjudicate() -> RELEASE, 0% refund, 3/3 criteria met, hash matched | `FINISHED_WITH_RETURN` | [0x3195744d…](https://explorer-studio.genlayer.com/tx/0x3195744dfdf5292774110600cabdaff24789fbf1d043de301b20109ef8dc186b) |

## Honest Known Limits
- **Payment Settlement Stubbed**: x402 payment rail settlement is stubbed; SmallClaims outputs the binding on-chain ruling (`RELEASE` / `REFUND` / `SPLIT`).
- **Windows `genlayer-test==0.30.2`**: `tests/test_small_claims.py` uses `gltest` Direct Mode for Linux/CI; on Windows 11, `gltest/direct/loader.py:325` can hang or hit `WinError 32`.
