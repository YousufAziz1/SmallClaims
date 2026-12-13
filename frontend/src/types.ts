export type AgreementStatus = 'OPEN' | 'DELIVERED' | 'DISPUTED' | 'RULED';

export type Verdict = 'RELEASE' | 'REFUND' | 'SPLIT';

export interface CriterionResult {
  id: number;
  met: boolean;
}

export interface Ruling {
  verdict: Verdict;
  refund_percent: number;
  reason_code: string;
  reason: string;
  criteria: CriterionResult[];
  hash_matched: boolean;
}

export interface Agreement {
  id: string;
  buyer: string;
  provider: string;
  spec: string;
  criteria: string[];
  price: string;
  deadline: string;
  terms_hash?: string;
  provider_accepted?: boolean;
  delivery_url: string;
  delivery_sha256: string;
  delivery_bytes_len?: number;
  zg_root_hash: string;
  status: AgreementStatus;
  claim_text: string;
  ruling: Ruling | null;
}

export interface ConsensusData {
  txHash: string;
  status?: string | number;
  statusName?: string;
  txExecutionResultName?: string;
  blockNumber?: string | number;
  leaderOnly?: boolean;
}

export type TxState =
  | { phase: 'idle' }
  | { phase: 'pending'; label: string }
  | { phase: 'success'; label: string; txHash?: string }
  | { phase: 'error'; message: string };
