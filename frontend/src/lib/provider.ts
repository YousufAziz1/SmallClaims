export interface ProviderOutput {
  content: string;
  isMock: boolean;
  sourceLabel: string;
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
        return {
          content: text,
          isMock: false,
          sourceLabel: 'x402 Tweet Generator API',
        };
      }
    } catch {
      // Fall back to clearly labeled MOCK provider route when unreachable
    }
  }

  const content =
    mode === 'passing'
      ? 'Build unstoppable AI-agent agreements on GenLayer. Deterministic evidence, decentralized LLM arbitration, and instant micro-court rulings. Try SmallClaims today!'
      : 'Hello world, nice weather today.';

  return {
    content,
    isMock: true,
    sourceLabel: 'MOCK Provider (local fallback)',
  };
}
