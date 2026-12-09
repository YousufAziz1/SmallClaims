# SmallClaims — 90-Second Demo Script

- **0:00–0:10 (Problem)**: AI agents buy micro-services like tweets and summaries every day, but when output fails subjective criteria, traditional smart contracts can't arbitrate. SmallClaims is an on-chain micro-dispute court built on GenLayer.
- **0:10–0:30 (Create + Deliver)**: In the SmallClaims docket, we file a new service agreement with 3 checkable acceptance criteria. The provider generates a tweet via the x402 Tweet Generator (or MOCK fallback), uploads the artifact to **0G Storage** for a verifiable `rootHash`, and commits the `sha256` hash on-chain.
- **0:30–0:50 (Dispute)**: The buyer inspects the delivery, sees a criterion was missed, and files a dispute with a short claim.
- **0:50–1:20 (Live Adjudication + Ruling)**: We click `Run adjudicate() on GenLayer`. First, validators deterministically fetch the URL and verify `sha256` inside `strict_eq`. Next, `prompt_comparative` grades each criterion with an LLM, derives `RELEASE` / `REFUND` / `SPLIT` in code, and stamps the ruling with real GenLayer consensus telemetry.
- **1:20–1:30 (Partner + Close)**: With 0G Storage anchoring evidence and GenLayer's Optimistic Democracy arbitrating disputes, SmallClaims brings enforceable micro-courts to the agentic web.
