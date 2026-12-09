import { Indexer, MemData } from '@0gfoundation/0g-storage-ts-sdk';
import { ethers } from 'ethers';

export const ZG_EVM_RPC = 'https://evmrpc-testnet.0g.ai';
export const ZG_INDEXER_RPC = 'https://indexer-storage-testnet-turbo.0g.ai';

export async function sha256Hex(content: string): Promise<string> {
  const bytes = new TextEncoder().encode(content);
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

export async function uploadTo0GStorage(
  content: string,
  privateKey?: string
): Promise<{ rootHash: string; txHash: string; explorerUrl: string }> {
  const pk = privateKey || import.meta.env.VITE_0G_PRIVATE_KEY;
  if (!pk) {
    throw new Error('Missing 0G testnet private key (VITE_0G_PRIVATE_KEY)');
  }

  const provider = new ethers.JsonRpcProvider(ZG_EVM_RPC);
  const signer = new ethers.Wallet(pk, provider);
  const indexer = new Indexer(ZG_INDEXER_RPC);

  const file = new MemData(new TextEncoder().encode(content));
  const [tree, merkleErr] = await file.merkleTree();
  if (merkleErr !== null || !tree) {
    throw new Error(`0G Merkle tree error: ${merkleErr}`);
  }
  const rootHash = tree.rootHash() ?? '';

  const [txHash, uploadErr] = await indexer.upload(file as any, ZG_EVM_RPC, signer as any);
  if (uploadErr !== null) {
    throw new Error(`0G Storage upload failed: ${uploadErr}`);
  }

  return {
    rootHash,
    txHash: String(txHash),
    explorerUrl: `https://chainscan-galileo.0g.ai/tx/${txHash}`,
  };
}
