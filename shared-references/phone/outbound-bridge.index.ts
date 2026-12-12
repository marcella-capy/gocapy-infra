// Click-to-call bridge for Capy principal lines (reviewable copy - see README.md).
//
// Flow: the call-tasks skill POSTs to Telnyx /v2/texml/calls/{Capy principal lines app}
// with To = Marcella's cell, From = the principal's line, Url = this function with
// ?target=<E.164>&line=<principal line>&name=<label>. When Marcella answers, Telnyx
// fetches this URL and we return TeXML that dials the target with the principal line
// as caller ID. This function only returns TeXML; it cannot start a call by itself.
// Inbound handling stays entirely in phone-lines (unchanged).
//
// v2: callback URLs are absolute https. req.url's origin is http inside the edge
//     runtime; Telnyx answered error 75300 and played "application error".
// v3: ring timeout 55s so slow-to-pick-up voicemail boxes still answer.
// v4: NO secret in this source. A request is accepted when EITHER
//       (a) it carries a valid Telnyx ed25519 signature
//           (headers telnyx-signature-ed25519 + telnyx-timestamp, checked against
//            the Supabase function secret TELNYX_PUBLIC_KEY), OR
//       (b) the function secret BRIDGE_TOKEN is set and ?token= matches it.
//     (b) exists because Telnyx's docs do not state that TeXML fetches are signed.
//     The log line below records which headers arrived, so one live call settles it.
//     Once (a) is seen working, delete the BRIDGE_TOKEN secret and (b) is off.
//
// Deploy with verify_jwt = false (Telnyx cannot send Supabase JWTs).

const SELF_URL = "https://qedvkecwtooqjoxkgrme.supabase.co/functions/v1/outbound-bridge";
const PUBLIC_KEY_B64 = Deno.env.get("TELNYX_PUBLIC_KEY") ?? "";
const BRIDGE_TOKEN = Deno.env.get("BRIDGE_TOKEN") ?? "";
const MAX_SKEW_SECONDS = 300;

const LINES = new Set([
  "+19495932145", "+19494090482", "+19493126568", "+19494090384",
  "+19495932811", "+19495932774", "+19495932822", "+19495932786",
  "+19495932799", "+19495932812", "+19495461242",
]);

function esc(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function xml(inner: string): Response {
  return new Response(
    `<?xml version="1.0" encoding="UTF-8"?><Response>${inner}</Response>`,
    { headers: { "Content-Type": "application/xml" } },
  );
}

function b64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64.trim());
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

let cachedKey: CryptoKey | null = null;
async function publicKey(): Promise<CryptoKey | null> {
  if (cachedKey) return cachedKey;
  if (!PUBLIC_KEY_B64) return null;
  try {
    const raw = b64ToBytes(PUBLIC_KEY_B64);
    // 32 bytes = a raw ed25519 key; anything longer is treated as DER (SPKI).
    cachedKey = await crypto.subtle.importKey(
      raw.length === 32 ? "raw" : "spki", raw, { name: "Ed25519" }, false, ["verify"],
    );
    return cachedKey;
  } catch (_e) {
    return null;
  }
}

// Telnyx signs "<timestamp>|<exact body bytes>". A GET has an empty body.
async function signatureOk(req: Request, body: string): Promise<boolean> {
  const sig = req.headers.get("telnyx-signature-ed25519") ?? "";
  const ts = req.headers.get("telnyx-timestamp") ?? "";
  if (!sig || !ts) return false;
  const age = Math.abs(Date.now() / 1000 - Number(ts));
  if (!Number.isFinite(age) || age > MAX_SKEW_SECONDS) return false;
  const key = await publicKey();
  if (!key) return false;
  try {
    return await crypto.subtle.verify(
      { name: "Ed25519" }, key, b64ToBytes(sig), new TextEncoder().encode(`${ts}|${body}`),
    );
  } catch (_e) {
    return false;
  }
}

// Constant-time compare so the token cannot be guessed a character at a time.
function sameString(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

Deno.serve(async (req: Request) => {
  const url = new URL(req.url);
  const body = req.method === "POST" ? await req.text() : "";

  const bySignature = await signatureOk(req, body);
  const given = url.searchParams.get("token") ?? "";
  const byToken = !bySignature && BRIDGE_TOKEN !== "" && sameString(given, BRIDGE_TOKEN);

  const stage = url.searchParams.get("stage") ?? "bridge";
  const target = url.searchParams.get("target") ?? "";
  const line = url.searchParams.get("line") ?? "";
  const name = url.searchParams.get("name") ?? "your contact";

  // Never logs the token, the signature or the key - only whether they were there.
  console.log(JSON.stringify({
    stage, target, line, name, method: req.method,
    auth: bySignature ? "signature" : byToken ? "token" : "refused",
    hasSignatureHeader: req.headers.has("telnyx-signature-ed25519"),
    hasTimestampHeader: req.headers.has("telnyx-timestamp"),
  }));

  if (!bySignature && !byToken) {
    return new Response("forbidden", { status: 403 });
  }

  const form = new URLSearchParams(body);

  if (stage === "after") {
    const status = form.get("DialCallStatus") ?? "";
    if (status && status !== "completed") {
      const what = status === "busy" ? "was busy" : status === "no-answer" ? "did not answer" : "could not be reached";
      return xml(`<Say>${esc(name)} ${what}. Goodbye.</Say><Hangup/>`);
    }
    return xml("<Hangup/>");
  }

  if (!/^\+1\d{10}$/.test(target) || !LINES.has(line)) {
    return xml("<Say>Sorry, this call is missing a valid number.</Say><Hangup/>");
  }

  // The callback carries the token only when this request itself came in by token.
  const tokenPart = byToken ? `&token=${encodeURIComponent(given)}` : "";
  const after = esc(`${SELF_URL}?stage=after&name=${encodeURIComponent(name)}${tokenPart}`);
  return xml(
    `<Say>Connecting you to ${esc(name)}.</Say>` +
      `<Dial callerId="${line}" timeout="55" action="${after}"><Number>${target}</Number></Dial>`,
  );
});
