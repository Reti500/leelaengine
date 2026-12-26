const TEXT_ENCODER = new TextEncoder();

function base64ToBytes(input: string): Uint8Array | null {
  const cleaned = input.trim();
  if (!cleaned) return null;
  try {
    const binary = atob(cleaned);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
  } catch {
    return null;
  }
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i] ?? 0);
  }
  return btoa(binary);
}

function decodeWebhookSecret(secret: string): Uint8Array {
  const cleaned = secret.trim();
  if (cleaned.startsWith("whsec_")) {
    const rawPart = cleaned.slice("whsec_".length);
    const decoded = base64ToBytes(rawPart);
    if (decoded && decoded.byteLength > 0) {
      return decoded;
    }
  }
  return TEXT_ENCODER.encode(cleaned);
}

function timingSafeEqualString(a: string, b: string): boolean {
  const bytesA = TEXT_ENCODER.encode(a);
  const bytesB = TEXT_ENCODER.encode(b);
  const maxLen = Math.max(bytesA.length, bytesB.length);
  let diff = bytesA.length ^ bytesB.length;
  for (let i = 0; i < maxLen; i += 1) {
    diff |= (bytesA[i] ?? 0) ^ (bytesB[i] ?? 0);
  }
  return diff === 0;
}

function getHeaderCaseInsensitive(
  headers: Headers | Record<string, string | string[] | undefined>,
  name: string
): string | undefined {
  const target = name.toLowerCase();
  if (typeof Headers !== "undefined" && headers instanceof Headers) {
    return headers.get(name) ?? undefined;
  }
  for (const [key, value] of Object.entries(headers)) {
    if (key.toLowerCase() === target) {
      if (Array.isArray(value)) return value[0];
      return value;
    }
  }
  return undefined;
}

export interface SignWebhookInput {
  secret: string;
  webhookId: string;
  timestamp: number;
  payload: string;
}

/**
 * Signs a raw JSON payload using Standard Webhooks HMAC-SHA256 (`v1,<base64>`).
 * Uses Web Crypto API so it works in Node 18+, Bun, Deno, and Edge runtimes.
 */
export async function signWebhookPayload(input: SignWebhookInput): Promise<string> {
  if (!globalThis.crypto?.subtle) {
    throw new Error("Web Crypto API (`crypto.subtle`) is not available in this runtime.");
  }
  const keyBytes = decodeWebhookSecret(input.secret);
  const keyBuffer = new ArrayBuffer(keyBytes.byteLength);
  new Uint8Array(keyBuffer).set(keyBytes);

  const key = await globalThis.crypto.subtle.importKey(
    "raw",
    keyBuffer,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const toSign = TEXT_ENCODER.encode(
    `${input.webhookId}.${input.timestamp}.${input.payload}`
  );
  const signatureBuffer = await globalThis.crypto.subtle.sign("HMAC", key, toSign);
  return `v1,${bytesToBase64(new Uint8Array(signatureBuffer))}`;
}

export interface VerifyWebhookInput {
  /** Signing secret (`whsec_...`) from your webhook configuration. */
  secret: string;
  /** Exact raw request body string (do not re-serialize parsed JSON). */
  payload: string;
  /** Request headers (`Headers` object or plain Node/Express header map). */
  headers: Headers | Record<string, string | string[] | undefined>;
  /** Max allowed clock skew in seconds (default: 300). Set to `0` to skip timestamp check. */
  toleranceSeconds?: number;
  /** Optional override for current UNIX timestamp in seconds (useful in tests). */
  nowSeconds?: number;
}

/**
 * Verifies a Standard Webhooks HMAC-SHA256 signature (`webhook-signature`) in constant time.
 */
export async function verifyWebhookSignature(input: VerifyWebhookInput): Promise<boolean> {
  const webhookId = getHeaderCaseInsensitive(input.headers, "webhook-id")?.trim();
  const timestampRaw = getHeaderCaseInsensitive(input.headers, "webhook-timestamp")?.trim();
  const signatureHeader = getHeaderCaseInsensitive(input.headers, "webhook-signature")?.trim();

  if (!webhookId || !timestampRaw || !signatureHeader) {
    return false;
  }

  const timestamp = Number(timestampRaw);
  if (!Number.isInteger(timestamp) || timestamp <= 0) {
    return false;
  }

  const tolerance = input.toleranceSeconds ?? 300;
  if (tolerance > 0) {
    const now = input.nowSeconds ?? Math.floor(Date.now() / 1000);
    if (Math.abs(now - timestamp) > tolerance) {
      return false;
    }
  }

  const expected = await signWebhookPayload({
    secret: input.secret,
    webhookId,
    timestamp,
    payload: input.payload,
  });

  let matched = false;
  for (const part of signatureHeader.split(/\s+/)) {
    const candidate = part.trim();
    if (!candidate) continue;
    if (timingSafeEqualString(candidate, expected)) {
      matched = true;
    }
  }
  return matched;
}
