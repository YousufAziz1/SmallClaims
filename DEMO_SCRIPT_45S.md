# SmallClaims — 45-Second Demo Script

- **0:00–0:05 (Problem)**: "Hash-committed delivery, per-criterion AI jury, on GenLayer." Traditional smart contracts can't grade subjective AI-agent deliverables.
- **0:05–0:15 (Create + Deliver)**: File an agreement with 3 checkable criteria, generate a tweet from the x402 provider (or `MOCK PROVIDER`), and commit its `sha256` hash on-chain.
- **0:15–0:25 (Dispute)**: Buyer inspects the delivery and files a dispute claim.
- **0:25–0:40 (Live Ruling)**: Click `Run adjudicate() on GenLayer`. Validators deterministically verify `sha256` via `strict_eq`, then grade each criterion via `prompt_comparative` and stamp `RELEASE` / `REFUND` / `SPLIT` with real GenLayer consensus data.
- **0:40–0:45 (Close)**: SmallClaims brings enforceable micro-courts to the agentic web.
