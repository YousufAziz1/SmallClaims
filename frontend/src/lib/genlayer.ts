import { createAccount, createClient } from 'genlayer-js';
import { studionet } from 'genlayer-js/chains';
import { TransactionStatus } from 'genlayer-js/types';
import type { Agreement, ConsensusData, Ruling } from '../types';

export const CONTRACT_ADDRESS =
  (import.meta.env.VITE_CONTRACT_ADDRESS as `0x${string}` | undefined) ||
  '0xc1F09149fC1eFd0f71b4eaF3656553D212Ba22d0';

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
