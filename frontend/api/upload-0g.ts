import { Indexer, MemData } from '@0gfoundation/0g-storage-ts-sdk';
import { ethers } from 'ethers';

const ZG_EVM_RPC = 'https://evmrpc-testnet.0g.ai';
const ZG_INDEXER_RPC = 'https://indexer-storage-testnet-turbo.0g.ai';

export default async function handler(req: any, res: any) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const privateKey = process.env.OG_PRIVATE_KEY;
  if (!privateKey) {
    return res.status(200).json({ uploaded: false, reason: '0G_NOT_CONFIGURED' });
  }

  try {
    const body = typeof req.body === 'string' ? JSON.parse(req.body) : req.body;
    const content = body?.content;
    if (!content || typeof content !== 'string') {
      return res.status(400).json({ error: 'Missing content string' });
    }

    const provider = new ethers.JsonRpcProvider(ZG_EVM_RPC);
    const signer = new ethers.Wallet(privateKey, provider);
    const indexer = new Indexer(ZG_INDEXER_RPC);

    const file = new MemData(new TextEncoder().encode(content));
    const [tree, merkleErr] = await file.merkleTree();
    if (merkleErr !== null || !tree) {
      return res.status(500).json({ error: `0G Merkle tree error: ${merkleErr}` });
    }
    const rootHash = tree.rootHash() ?? '';

    const [txHash, uploadErr] = await indexer.upload(file as any, ZG_EVM_RPC, signer as any);
    if (uploadErr !== null) {
      return res.status(500).json({ error: `0G Storage upload failed: ${uploadErr}` });
    }

    return res.status(200).json({
      uploaded: true,
      rootHash,
      txHash: String(txHash),
    });
  } catch (err: any) {
    return res.status(500).json({ error: err?.message || '0G upload error' });
  }
}
