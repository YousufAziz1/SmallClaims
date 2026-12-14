import { createAccount, createClient } from 'genlayer-js';
import { studionet } from 'genlayer-js/chains';
import { TransactionStatus } from 'genlayer-js/types';
import type { Agreement, ConsensusData, Ruling } from '../types';

// Corrected deployment (party-authenticated flow). Hardcoded so a stale
// VITE_CONTRACT_ADDRESS env override cannot silently point the live app at
// the superseded pre-fix contract 0x68c67d8b31F7501ed1045797dFa17412FEc68076.
export const CONTRACT_ADDRESS =
  '0x6BCB9c2ECae6e9E36AEbc757A50033F33897E348' as `0x${string}`;

export const EXPLORER_BASE = 'https://studio.genlayer.com/transactions';

export function getGenLayerClient(privateKey?: string) {
  const pk = privateKey || (import.meta.env.VITE_GENLAYER_PRIVATE_KEY as string | undefined);
  const account = pk ? createAccount(pk as `0x${string}`) : createAccount();
  const client = createClient({
    chain: studionet,
    account,
  });
  return { client, account };
}

export type PartyRole = 'buyer' | 'provider';
export type PartyClient = ReturnType<typeof getGenLayerClient>;

function loadOrCreatePrivateKey(role: PartyRole): `0x${string}` {
  const storageKey = `smallclaims.${role}.privateKey`;
  try {
    const existing = window.localStorage.getItem(storageKey);
    if (existing && /^0x[0-9a-fA-F]{64}$/.test(existing)) {
      return existing as `0x${string}`;
    }
  } catch {
    // localStorage unavailable; fall through to an ephemeral key.
  }
  const bytes = new Uint8Array(32);
  window.crypto.getRandomValues(bytes);
  const pk = ('0x' +
    Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')) as `0x${string}`;
  try {
    window.localStorage.setItem(storageKey, pk);
  } catch {
    // Non-fatal: the party wallet just won't persist across reloads.
  }
  return pk;
}

/**
 * Two distinct, persistent demo party wallets. The corrected contract binds
 * each action to an authenticated party (buyer creates/disputes, provider
 * accepts/delivers), so a single shared wallet cannot run the flow.
 * Keys are browser-local demo keys for Studionet test GEN only.
 */
export function getPartyClients(): Record<PartyRole, PartyClient> {
  return {
    buyer: getGenLayerClient(loadOrCreatePrivateKey('buyer')),
    provider: getGenLayerClient(loadOrCreatePrivateKey('provider')),
  };
}

/** Best-effort Studionet faucet top-up so fresh demo wallets can pay fees. */
export async function fundDemoWallet(address: string): Promise<void> {
  try {
    await fetch('https://studio.genlayer.com/api', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'sim_fundAccount',
        params: [address, '1000000000000000000'],
      }),
    });
  } catch {
    // Ignore: writes will surface a clear error if the wallet is unfunded.
  }
}

export async function listAgreements(
  client: ReturnType<typeof createClient>
): Promise<Agreement[]> {
  const raw = await client.readContract({
    address: CONTRACT_ADDRESS,
    functionName: 'list_agreements',
    args: [],
  });
  if (!raw) return [];
  return typeof raw === 'string' ? JSON.parse(raw) : (raw as unknown as Agreement[]);
}

export async function getAgreement(
  client: ReturnType<typeof createClient>,
  agreementId: string
): Promise<Agreement> {
  const raw = await client.readContract({
    address: CONTRACT_ADDRESS,
    functionName: 'get_agreement',
    args: [agreementId],
  });
  return typeof raw === 'string' ? JSON.parse(raw) : (raw as unknown as Agreement);
}

export async function getRuling(
  client: ReturnType<typeof createClient>,
  agreementId: string
): Promise<Ruling | null> {
  const raw = await client.readContract({
    address: CONTRACT_ADDRESS,
    functionName: 'get_ruling',
    args: [agreementId],
  });
  if (!raw) return null;
  return typeof raw === 'string' ? JSON.parse(raw) : (raw as unknown as Ruling | null);
}

export async function writeAndWait(
  client: ReturnType<typeof createClient>,
  functionName: string,
  args: unknown[]
): Promise<{ txHash: string; consensus: ConsensusData }> {
  const writePayload = {
    address: CONTRACT_ADDRESS,
    functionName,
    args: args as any,
    value: 0n,
  };

  let fees: { distribution: unknown; feeValue: unknown } | undefined;
  if (typeof (client as any).estimateTransactionFeesForWrite === 'function') {
    const estimate = await (client as any).estimateTransactionFeesForWrite(writePayload);
    if (estimate?.distribution !== undefined && estimate?.feeValue !== undefined) {
      fees = {
        distribution: estimate.distribution,
        feeValue: estimate.feeValue,
      };
    }
  }

  const txHash = await client.writeContract({
    ...writePayload,
    ...(fees ? { fees } : {}),
  } as any);

  const receipt = await client.waitForTransactionReceipt({
    hash: txHash,
    status: TransactionStatus.ACCEPTED,
    retries: 60,
    interval: 5000,
  });

  const r = receipt as Record<string, any>;
  const consensus: ConsensusData = {
    txHash: String(txHash),
    status: r?.status,
    statusName: r?.statusName,
    txExecutionResultName: r?.txExecutionResultName,
    blockNumber: r?.blockNumber,
    leaderOnly: r?.leaderOnly,
  };

  return { txHash: String(txHash), consensus };
}
