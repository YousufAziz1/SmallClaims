# SmallClaims — Submission Notes

SmallClaims is an on-chain micro-dispute court for AI-agent service deals, built on a GenLayer Intelligent Contract (`studionet`).

- **Live App**: https://frontend-1x81.vercel.app
- **Corrected Contract**: `0x6BCB9c2ECae6e9E36AEbc757A50033F33897E348`
- **Source**: https://github.com/YousufAziz1/SmallClaims/blob/main/contracts/small_claims.py

Corrected flow: the authenticated buyer creates an agreement with 3-5 checkable criteria, bound by an on-chain `terms_hash`. Only the named provider can `accept_agreement(terms_hash)` and submit delivery; the contract fetches the delivery URL under `strict_eq`, rejects empty/oversized (>4,000-byte) content before commitment, and commits the SHA-256 of the exact bytes served. Only the buyer can open a dispute. `adjudicate()` re-fetches and hash-verifies the complete artifact, then grades criteria under comparative consensus requiring complete unique criterion IDs and identical met flags, verdict, and refund_percent, with verdict/refund consistency enforced in code.

Evidence agreement `evidence-mxnrpto0` (buyer/provider/third-party wallets, negative authorization and oversized-delivery checks, final RELEASE ruling at 0% refund) is documented with transaction links in the README's "Corrected-Flow Evidence" section. Payment settlement (x402) is stubbed; the court outputs binding on-chain rulings.
