import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  XCircle,
  Scale,
  FileText,
  Plus,
  ArrowLeft,
  ExternalLink,
  Loader2,
  AlertTriangle,
} from 'lucide-react';
import type { Agreement, ConsensusData, TxState } from './types';
import {
  CONTRACT_ADDRESS,
  EXPLORER_BASE,
  fundDemoWallet,
  getPartyClients,
  listAgreements,
  writeAndWait,
  type PartyClient,
  type PartyRole,
} from './lib/genlayer';
import { sha256Hex } from './lib/hash';
import { generateTweetDelivery } from './lib/provider';

type View = 'list' | 'new' | 'detail';

const TIMELINE_STEPS = ['OPEN', 'DELIVERED', 'DISPUTED', 'RULED'] as const;

export function App() {
  const [view, setView] = useState<View>('list');
  const [agreements, setAgreements] = useState<Agreement[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [txState, setTxState] = useState<TxState>({ phase: 'idle' });
  const [consensusMap, setConsensusMap] = useState<Record<string, ConsensusData>>({});
  const [parties, setParties] = useState<Record<PartyRole, PartyClient> | null>(null);

  // New agreement form state. Buyer/provider are the two persistent demo
  // party wallets; the contract requires the authenticated caller to match
  // the named party for create/accept/deliver/dispute.
  const [buyer, setBuyer] = useState('');
  const [provider, setProvider] = useState('');
  const [spec, setSpec] = useState('Generate a promotional tweet for GenLayer SmallClaims');
  const [criteriaText, setCriteriaText] = useState(
    'Tweet is under 280 characters\nTweet mentions GenLayer\nTweet includes a clear call to action'
  );
  const [price, setPrice] = useState('0.50 USDC');
  const [deadline, setDeadline] = useState('2026-12-31T23:59:59Z');

  // Delivery & dispute form state
  const [deliveryUrl, setDeliveryUrl] = useState('');
  const [deliveryContent, setDeliveryContent] = useState('');
  const [deliverySource, setDeliverySource] = useState<{
    isMock: boolean;
    label: string;
    receiptTxHash?: string;
  } | null>(null);
  const [claimText, setClaimText] = useState('');

  useEffect(() => {
    const partyClients = getPartyClients();
    setParties(partyClients);
    setBuyer(partyClients.buyer.account.address);
    setProvider(partyClients.provider.account.address);
    void fundDemoWallet(partyClients.buyer.account.address);
    void fundDemoWallet(partyClients.provider.account.address);
    refreshAgreements(partyClients.buyer.client);
  }, []);

  async function refreshAgreements(client = parties?.buyer.client) {
    if (!client) return;
    setLoading(true);
    setError(null);
    try {
      if (CONTRACT_ADDRESS === '0x0000000000000000000000000000000000000000') {
        setAgreements([]);
        setLoading(false);
        return;
      }
      const items = await listAgreements(client);
      setAgreements(items);
    } catch (e: any) {
      setError(e?.message || 'Failed to load agreements from GenLayer');
    } finally {
      setLoading(false);
    }
  }

  const selected = agreements.find((a) => a.id === selectedId) || null;

  async function handleCreateAgreement(e: React.FormEvent) {
    e.preventDefault();
    if (!parties) return;
    const criteria = criteriaText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean);
    if (criteria.length < 3 || criteria.length > 5) {
      setTxState({ phase: 'error', message: 'Provide 3 to 5 acceptance criteria (one per line).' });
      return;
    }
    const id = `case-${Date.now().toString(36)}`;
    setTxState({ phase: 'pending', label: 'Filing agreement on GenLayer...' });
    try {
      const { txHash, consensus } = await writeAndWait(parties.buyer.client, 'create_agreement', [
        id,
        buyer,
        provider,
        spec,
        JSON.stringify(criteria),
        price,
        deadline,
      ]);
      setConsensusMap((prev) => ({ ...prev, [id]: consensus }));
      setTxState({ phase: 'success', label: 'Agreement filed on-chain', txHash });
      await refreshAgreements(parties.buyer.client);
      setSelectedId(id);
      setView('detail');
    } catch (err: any) {
      setTxState({ phase: 'error', message: err?.message || 'Transaction failed' });
    }
  }

  async function handleGenerateFromProvider(mode: 'passing' | 'failing') {
    if (!selected) return;
    const out = await generateTweetDelivery(selected.spec, mode);
    setDeliveryContent(out.content);
    setDeliverySource({
      isMock: out.isMock,
      label: out.sourceLabel,
      receiptTxHash: out.receiptTxHash,
    });
    setDeliveryUrl(out.url);
  }

  async function handleAcceptAgreement() {
    if (!parties || !selected || !selected.terms_hash) return;
    setTxState({ phase: 'pending', label: 'Accepting agreement terms on GenLayer...' });
    try {
      const { txHash, consensus } = await writeAndWait(parties.provider.client, 'accept_agreement', [
        selected.id,
        selected.terms_hash,
      ]);
      setConsensusMap((prev) => ({ ...prev, [selected.id]: consensus }));
      setTxState({ phase: 'success', label: 'Agreement terms accepted by provider', txHash });
      await refreshAgreements(parties.buyer.client);
    } catch (err: any) {
      setTxState({ phase: 'error', message: err?.message || 'Accept failed' });
    }
  }

  async function handleSubmitDelivery(e: React.FormEvent) {
    e.preventDefault();
    if (!parties || !selected) return;
    setTxState({ phase: 'pending', label: 'Contract fetching exact delivery bytes & committing SHA-256...' });
    try {
      const payloadText = deliveryContent || deliveryUrl;
      const byteLength = new TextEncoder().encode(payloadText).length;
      if (byteLength > 4000) {
        setTxState({ phase: 'error', message: `Delivery exceeds 4000-byte limit (${byteLength} bytes).` });
        return;
      }
      const hash = await sha256Hex(payloadText);
      const { txHash, consensus } = await writeAndWait(parties.provider.client, 'submit_delivery', [
        selected.id,
        deliveryUrl,
        hash,
        '',
      ]);
      setConsensusMap((prev) => ({ ...prev, [selected.id]: consensus }));
      setTxState({ phase: 'success', label: 'Delivery committed on-chain', txHash });
      await refreshAgreements(parties.buyer.client);
    } catch (err: any) {
      setTxState({ phase: 'error', message: err?.message || 'Delivery failed' });
    }
  }

  async function handleOpenDispute(e: React.FormEvent) {
    e.preventDefault();
    if (!parties || !selected) return;
    setTxState({ phase: 'pending', label: 'Opening dispute on GenLayer...' });
    try {
      const { txHash, consensus } = await writeAndWait(parties.buyer.client, 'open_dispute', [
        selected.id,
        claimText,
      ]);
      setConsensusMap((prev) => ({ ...prev, [selected.id]: consensus }));
      setTxState({ phase: 'success', label: 'Dispute filed', txHash });
      await refreshAgreements(parties.buyer.client);
    } catch (err: any) {
      setTxState({ phase: 'error', message: err?.message || 'Dispute failed' });
    }
  }

  async function handleAdjudicate() {
    if (!parties || !selected) return;
    setTxState({ phase: 'pending', label: 'Adjudicating via GenLayer validators...' });
    try {
      const { txHash, consensus } = await writeAndWait(parties.buyer.client, 'adjudicate', [
        selected.id,
      ]);
      setConsensusMap((prev) => ({ ...prev, [selected.id]: consensus }));
      setTxState({ phase: 'success', label: 'Ruling finalized on-chain', txHash });
      await refreshAgreements(parties.buyer.client);
    } catch (err: any) {
      setTxState({ phase: 'error', message: err?.message || 'Adjudication failed' });
    }
  }

  return (
    <div className="min-h-screen bg-[#FBF8F1] text-[#181613]">
      {/* Header */}
      <header className="border-b border-[#D9D0BE] bg-[#FFFDF8]">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3 px-4 py-4">
          <button
            onClick={() => setView('list')}
            className="flex items-center gap-2.5 text-left"
          >
            <Scale className="h-6 w-6 text-[#B42318]" />
            <div>
              <h1 className="font-serif text-xl font-bold tracking-tight">SmallClaims</h1>
              <p className="text-xs text-[#6B6459]">AI-Agent Micro-Dispute Court · GenLayer</p>
            </div>
          </button>

          <div className="flex items-center gap-2">
            <span className="rounded border border-[#D9D0BE] bg-[#FBF8F1] px-2.5 py-1 font-mono text-xs text-[#4A443B]">
              {parties
                ? `Buyer ${parties.buyer.account.address.slice(0, 6)}…${parties.buyer.account.address.slice(-4)} · Provider ${parties.provider.account.address.slice(0, 6)}…${parties.provider.account.address.slice(-4)}`
                : 'Connecting…'}
            </span>
            <button
              onClick={() => setView('new')}
              className="inline-flex items-center gap-1.5 rounded bg-[#181613] px-3 py-1.5 text-xs font-medium text-[#FFFDF8] hover:bg-[#332E28]"
            >
              <Plus className="h-3.5 w-3.5" />
              New Filing
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-6">
        {/* Transaction Banner */}
        {txState.phase !== 'idle' && (
          <div
            className={`mb-5 flex items-center justify-between gap-3 rounded border px-4 py-3 text-sm ${
              txState.phase === 'error'
                ? 'border-[#B42318] bg-[#FEF3F2] text-[#B42318]'
                : txState.phase === 'success'
                ? 'border-[#2E6F40] bg-[#F2FBF4] text-[#1E4D2B]'
                : 'border-[#D9D0BE] bg-[#FFFDF8] text-[#181613]'
            }`}
          >
            <div className="flex items-center gap-2">
              {txState.phase === 'pending' && <Loader2 className="h-4 w-4 animate-spin" />}
              {txState.phase === 'error' && <AlertTriangle className="h-4 w-4" />}
              {txState.phase === 'success' && <CheckCircle2 className="h-4 w-4" />}
              <span>
                {txState.phase === 'error' ? txState.message : txState.label}
              </span>
            </div>
            {txState.phase === 'success' && txState.txHash && (
              <a
                href={`${EXPLORER_BASE}/${txState.txHash}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-mono text-xs underline"
              >
                {txState.txHash.slice(0, 10)}…
                <ExternalLink className="h-3 w-3" />
              </a>
            )}
          </div>
        )}

        {/* VIEW 1: AGREEMENTS LIST */}
        {view === 'list' && (
          <section>
            <div className="mb-4 flex items-baseline justify-between">
              <h2 className="font-serif text-2xl font-semibold">Court Docket</h2>
              <span className="font-mono text-xs text-[#6B6459]">
                Contract: {CONTRACT_ADDRESS.slice(0, 8)}…{CONTRACT_ADDRESS.slice(-4)}
              </span>
            </div>

            {loading ? (
              <div className="paper-card flex items-center justify-center gap-2 p-8 text-sm text-[#6B6459]">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading docket from GenLayer…
              </div>
            ) : error ? (
              <div className="paper-card border-[#B42318] p-6 text-sm text-[#B42318]">
                {error}
              </div>
            ) : agreements.length === 0 ? (
              <div className="paper-card p-8 text-center">
                <FileText className="mx-auto mb-2 h-8 w-8 text-[#8C8375]" />
                <p className="font-serif text-lg font-medium">No filings on this docket yet</p>
                <p className="mt-1 text-sm text-[#6B6459]">
                  Create a new service agreement to test delivery, dispute, and AI adjudication.
                </p>
                <button
                  onClick={() => setView('new')}
                  className="mt-4 rounded bg-[#181613] px-4 py-2 text-xs font-medium text-[#FFFDF8]"
                >
                  File First Agreement
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {agreements.map((agr) => (
                  <button
                    key={agr.id}
                    onClick={() => {
                      setSelectedId(agr.id);
                      setView('detail');
                    }}
                    className="paper-card block w-full p-4 text-left transition hover:border-[#181613]"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-xs font-semibold text-[#6B6459]">
                        #{agr.id}
                      </span>
                      <div className="flex items-center gap-2">
                        {agr.delivery_url.includes('/deliverables/') && (
                          <span className="rounded border border-[#B45309] bg-[#FEF3C7] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#92400E]">
                            MOCK PROVIDER
                          </span>
                        )}
                        <span
                          className={`rounded border px-2 py-0.5 font-mono text-[11px] font-semibold ${
                            agr.status === 'RULED'
                              ? 'stamp-red bg-[#FEF3F2]'
                              : 'border-[#D9D0BE] bg-[#FBF8F1] text-[#4A443B]'
                          }`}
                        >
                          {agr.ruling ? `${agr.status} · ${agr.ruling.verdict}` : agr.status}
                        </span>
                      </div>
                    </div>
                    <p className="mt-2 font-serif text-lg font-medium">{agr.spec}</p>
                    <div className="mt-2 flex flex-wrap gap-4 font-mono text-xs text-[#6B6459]">
                      <span>Price: {agr.price}</span>
                      <span>Criteria: {agr.criteria.length}</span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </section>
        )}

        {/* VIEW 2: NEW AGREEMENT */}
        {view === 'new' && (
          <section className="paper-card p-6">
            <button
              onClick={() => setView('list')}
              className="mb-4 inline-flex items-center gap-1 text-xs font-medium text-[#6B6459] hover:text-[#181613]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Docket
            </button>
            <h2 className="font-serif text-2xl font-semibold">New Service Agreement</h2>
            <p className="mt-1 text-sm text-[#6B6459]">
              Define 3–5 checkable acceptance criteria. Payment rail settlement is stubbed; the court outputs the binding ruling.
            </p>

            <form onSubmit={handleCreateAgreement} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-[#4A443B]">Buyer Address (authenticated demo buyer wallet)</label>
                  <input
                    value={buyer}
                    readOnly
                    className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 font-mono text-xs"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#4A443B]">Provider Address (authenticated demo provider wallet)</label>
                  <input
                    value={provider}
                    readOnly
                    className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 font-mono text-xs"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-[#4A443B]">Service Specification</label>
                <input
                  value={spec}
                  onChange={(e) => setSpec(e.target.value)}
                  className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#4A443B]">
                  Acceptance Criteria (3–5 sentences, one per line)
                </label>
                <textarea
                  rows={4}
                  value={criteriaText}
                  onChange={(e) => setCriteriaText(e.target.value)}
                  className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 text-sm"
                  required
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-[#4A443B]">Price (Display Units)</label>
                  <input
                    value={price}
                    onChange={(e) => setPrice(e.target.value)}
                    className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 font-mono text-xs"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#4A443B]">Deadline</label>
                  <input
                    value={deadline}
                    onChange={(e) => setDeadline(e.target.value)}
                    className="mt-1 w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 font-mono text-xs"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                className="rounded bg-[#181613] px-4 py-2 text-sm font-medium text-[#FFFDF8] hover:bg-[#332E28]"
              >
                File Agreement On-Chain
              </button>
            </form>
          </section>
        )}

        {/* VIEW 3: AGREEMENT DETAIL */}
        {view === 'detail' && selected && (
          <div className="space-y-5">
            <button
              onClick={() => setView('list')}
              className="inline-flex items-center gap-1 text-xs font-medium text-[#6B6459] hover:text-[#181613]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Docket
            </button>

            {/* Timeline */}
            <div className="paper-card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs text-[#6B6459]">CASE #{selected.id}</span>
                <div className="flex items-center gap-2">
                  {selected.delivery_url.includes('/deliverables/') && (
                    <span className="rounded border border-[#B45309] bg-[#FEF3C7] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#92400E]">
                      MOCK PROVIDER
                    </span>
                  )}
                  <span className="font-mono text-xs text-[#6B6459]">{selected.price}</span>
                </div>
              </div>
              <h2 className="mt-1 font-serif text-2xl font-semibold">{selected.spec}</h2>

              <div className="mt-5 grid grid-cols-4 gap-2 border-t border-[#D9D0BE] pt-4 text-center">
                {TIMELINE_STEPS.map((step, idx) => {
                  const currentIdx = TIMELINE_STEPS.indexOf(selected.status);
                  const active = idx <= currentIdx;
                  return (
                    <div key={step} className="flex flex-col items-center">
                      <div
                        className={`h-2.5 w-2.5 rounded-full ${
                          active ? 'bg-[#181613]' : 'bg-[#D9D0BE]'
                        }`}
                      />
                      <span
                        className={`mt-1.5 font-mono text-[10px] ${
                          active ? 'font-semibold text-[#181613]' : 'text-[#8C8375]'
                        }`}
                      >
                        {step === 'OPEN' ? 'Created' : step.charAt(0) + step.slice(1).toLowerCase()}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Accept Agreement (if OPEN & not yet accepted) */}
            {selected.status === 'OPEN' && !selected.provider_accepted && (
              <div className="paper-card p-5">
                <h3 className="font-serif text-lg font-semibold">Provider Acceptance Required</h3>
                <p className="mt-1 font-mono text-xs text-[#6B6459]">
                  Terms Hash: {selected.terms_hash}
                </p>
                <button
                  onClick={handleAcceptAgreement}
                  className="mt-3 rounded bg-[#181613] px-4 py-2 text-xs font-medium text-[#FFFDF8]"
                >
                  Accept Agreement Terms (Provider)
                </button>
              </div>
            )}

            {/* Delivery Form (if OPEN & accepted) */}
            {selected.status === 'OPEN' && selected.provider_accepted && (
              <div className="paper-card p-5">
                <h3 className="font-serif text-lg font-semibold">Submit Provider Delivery</h3>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => handleGenerateFromProvider('passing')}
                    className="rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-1.5 text-xs font-medium hover:border-[#181613]"
                  >
                    Generate Passing Tweet
                  </button>
                  <button
                    type="button"
                    onClick={() => handleGenerateFromProvider('failing')}
                    className="rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-1.5 text-xs font-medium hover:border-[#181613]"
                  >
                    Generate Failing Tweet
                  </button>
                </div>
                {deliverySource && (
                  <div className="mt-2 flex flex-wrap items-center gap-2 font-mono text-xs">
                    {deliverySource.isMock ? (
                      <span className="rounded border border-[#B45309] bg-[#FEF3C7] px-2 py-0.5 font-semibold text-[#92400E]">
                        MOCK PROVIDER
                      </span>
                    ) : (
                      <span className="rounded border border-[#2E6F40] bg-[#F2FBF4] px-2 py-0.5 font-semibold text-[#1E4D2B]">
                        {deliverySource.label}
                      </span>
                    )}
                    {deliverySource.receiptTxHash && (
                      <span className="text-[#4A443B]">
                        Provider receipt: {deliverySource.receiptTxHash}
                      </span>
                    )}
                  </div>
                )}
                <form onSubmit={handleSubmitDelivery} className="mt-3 space-y-3">
                  <textarea
                    rows={3}
                    placeholder="Delivered content (exact bytes served at the delivery URL)..."
                    value={deliveryContent}
                    readOnly
                    className="w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 text-sm"
                    required
                  />
                  <input
                    placeholder="Delivery URL (auto-filled or custom)"
                    value={deliveryUrl}
                    onChange={(e) => setDeliveryUrl(e.target.value)}
                    className="w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 font-mono text-xs"
                    required
                  />
                  <p className="text-xs text-[#6B6459]">
                    The contract fetches this URL itself, rejects content over 4,000 bytes before
                    commitment, and commits the SHA-256 of the exact bytes served.
                  </p>
                  <button
                    type="submit"
                    className="rounded bg-[#181613] px-4 py-2 text-xs font-medium text-[#FFFDF8]"
                  >
                    Commit Exact Bytes & Submit Delivery (Provider)
                  </button>
                </form>
              </div>
            )}

            {/* Dispute Form (if DELIVERED) */}
            {selected.status === 'DELIVERED' && (
              <div className="paper-card p-5">
                <h3 className="font-serif text-lg font-semibold">Open Buyer Dispute</h3>
                <form onSubmit={handleOpenDispute} className="mt-3 space-y-3">
                  <textarea
                    rows={3}
                    placeholder="Describe which acceptance criteria were violated..."
                    value={claimText}
                    onChange={(e) => setClaimText(e.target.value)}
                    className="w-full rounded border border-[#D9D0BE] bg-[#FBF8F1] px-3 py-2 text-sm"
                    required
                  />
                  <button
                    type="submit"
                    className="rounded bg-[#B42318] px-4 py-2 text-xs font-medium text-[#FFFDF8]"
                  >
                    File Dispute (Buyer)
                  </button>
                </form>
              </div>
            )}

            {/* Adjudicate Button (if DISPUTED) */}
            {selected.status === 'DISPUTED' && (
              <div className="paper-card p-5">
                <h3 className="font-serif text-lg font-semibold">Ready for Adjudication</h3>
                <p className="mt-1 text-sm text-[#6B6459]">
                  Claim: “{selected.claim_text}”
                </p>
                <button
                  onClick={handleAdjudicate}
                  className="mt-4 rounded bg-[#B42318] px-4 py-2 text-sm font-medium text-[#FFFDF8]"
                >
                  Run adjudicate() on GenLayer (Buyer)
                </button>
              </div>
            )}

            {/* VIEW 4: RULING & REAL CONSENSUS PANEL */}
            {selected.ruling && (
              <div className="paper-card border-[#B42318] p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="font-mono text-xs text-[#6B6459]">FINAL RULING</span>
                    <div className="mt-1 flex items-center gap-3">
                      <span className="stamp-red inline-block -rotate-2 rounded border-2 px-3 py-1 font-serif text-xl font-bold uppercase tracking-wider">
                        {selected.ruling.verdict}
                      </span>
                      <span className="font-mono text-sm">
                        Refund: {selected.ruling.refund_percent}%
                      </span>
                    </div>
                  </div>
                  <span
                    className={`rounded border px-2.5 py-1 font-mono text-xs ${
                      selected.ruling.hash_matched
                        ? 'border-[#2E6F40] text-[#1E4D2B]'
                        : 'border-[#B42318] text-[#B42318]'
                    }`}
                  >
                    {selected.ruling.hash_matched ? 'SHA-256 Verified' : 'SHA-256 Mismatch'}
                  </span>
                </div>

                <p className="mt-4 text-sm text-[#4A443B]">{selected.ruling.reason}</p>

                {selected.ruling.criteria.length > 0 && (
                  <div className="mt-4 space-y-2 border-t border-[#D9D0BE] pt-4">
                    <h4 className="font-mono text-xs font-semibold uppercase text-[#6B6459]">
                      Per-Criterion Grading
                    </h4>
                    {selected.criteria.map((text, idx) => {
                      const res = selected.ruling?.criteria.find((c) => c.id === idx);
                      const met = res?.met ?? false;
                      return (
                        <div key={idx} className="flex items-start gap-2 text-sm">
                          {met ? (
                            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#1E4D2B]" />
                          ) : (
                            <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#B42318]" />
                          )}
                          <span>{text}</span>
                        </div>
                      );
                    })}
                  </div>
                )}

                <p className="mt-4 font-mono text-[11px] text-[#6B6459]">
                  Settlement Note: Payment rail settlement (x402) is stubbed; this court outputs the binding ruling.
                </p>
              </div>
            )}

            {/* Real Consensus Telemetry Panel */}
            {consensusMap[selected.id] && (
              <div className="paper-card p-5">
                <h4 className="font-mono text-xs font-semibold uppercase text-[#6B6459]">
                  GenLayer Consensus Data
                </h4>
                <dl className="mt-3 grid gap-2 font-mono text-xs sm:grid-cols-2">
                  <div>
                    <dt className="text-[#6B6459]">Tx Hash</dt>
                    <dd className="truncate">
                      <a
                        href={`${EXPLORER_BASE}/${consensusMap[selected.id].txHash}`}
                        target="_blank"
                        rel="noreferrer"
                        className="underline"
                      >
                        {consensusMap[selected.id].txHash}
                      </a>
                    </dd>
                  </div>
                  {consensusMap[selected.id].statusName && (
                    <div>
                      <dt className="text-[#6B6459]">Status</dt>
                      <dd>{consensusMap[selected.id].statusName}</dd>
                    </div>
                  )}
                  {consensusMap[selected.id].txExecutionResultName && (
                    <div>
                      <dt className="text-[#6B6459]">Execution Result</dt>
                      <dd>{consensusMap[selected.id].txExecutionResultName}</dd>
                    </div>
                  )}
                  {consensusMap[selected.id].blockNumber !== undefined && (
                    <div>
                      <dt className="text-[#6B6459]">Block</dt>
                      <dd>{String(consensusMap[selected.id].blockNumber)}</dd>
                    </div>
                  )}
                </dl>
              </div>
            )}
          </div>
        )}
      </main>

      <footer className="mx-auto max-w-4xl border-t border-[#D9D0BE] px-4 py-4 text-center font-mono text-[11px] text-[#6B6459]">
        failing-tweet.txt is a deliberately failing demo deliverable.
      </footer>
    </div>
  );
}

export default App;
