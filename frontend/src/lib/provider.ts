export interface ProviderOutput {
  content: string;
  url: string;
  isMock: boolean;
  sourceLabel: string;
  receiptTxHash?: string;
}

const PROVIDER_API_URL = import.meta.env.VITE_PROVIDER_API_URL as string | undefined;

export async function generateTweetDelivery(
  spec: string,
  mode: 'passing' | 'failing' = 'passing'
): Promise<ProviderOutput> {
  if (PROVIDER_API_URL) {
    try {
      const res = await fetch(PROVIDER_API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: spec, mode }),
      });
      if (res.ok) {
        const data = await res.json();
        const text = typeof data === 'string' ? data : data.tweet || data.output || JSON.stringify(data);
        const url = typeof data === 'object' && data?.url ? data.url : PROVIDER_API_URL;
        const receiptTxHash = typeof data === 'object' ? (data.txHash || data.paymentTxHash || undefined) : undefined;
        return {
          content: text,
          url,
          isMock: false,
          sourceLabel: 'x402 Tweet Generator API',
          receiptTxHash,
        };
      }
    } catch {
      // Fall back to clearly labeled MOCK provider route when unreachable
    }
  }

  const origin =
    typeof window !== 'undefined' && window.location.origin.startsWith('https://')
      ? window.location.origin
      : 'https://frontend-1x81.vercel.app';

  const content =
    mode === 'passing'
      ? 'Build unstoppable AI-agent agreements on GenLayer. Deterministic evidence, decentralized LLM arbitration, and instant micro-court rulings. Try SmallClaims today!'
      : 'Hello world, nice weather today.';

  const url =
    mode === 'passing'
      ? `${origin}/deliverables/passing-tweet.txt`
      : `${origin}/deliverables/failing-tweet.txt`;

  return {
    content,
    url,
    isMock: true,
    sourceLabel: 'MOCK PROVIDER',
  };
}
