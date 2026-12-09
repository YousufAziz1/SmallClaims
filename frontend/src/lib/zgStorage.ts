export async function sha256Hex(content: string): Promise<string> {
  const bytes = new TextEncoder().encode(content);
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

export async function uploadTo0GStorage(
  content: string,
  filename?: string
): Promise<{ uploaded: boolean; rootHash: string; txHash?: string; reason?: string }> {
  try {
    const res = await fetch('/api/upload-0g', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, filename }),
    });
    if (!res.ok) {
      return { uploaded: false, rootHash: '', reason: `HTTP_${res.status}` };
    }
    const data = await res.json();
    return {
      uploaded: Boolean(data?.uploaded),
      rootHash: data?.rootHash || '',
      txHash: data?.txHash,
      reason: data?.reason,
    };
  } catch {
    return { uploaded: false, rootHash: '', reason: 'NETWORK_ERROR' };
  }
}
