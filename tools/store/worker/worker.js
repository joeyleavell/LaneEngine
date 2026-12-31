// Hands out the store's files to whoever has an invite code. The bucket itself is private.
// invites.json in the bucket (publish.py writes it) has each code's SHA-256, never the code.
const FILES = /^\/(store\.json|games\/[a-z0-9-]{1,64}\/[0-9]{1,9}\.json|files\/[0-9a-f]{2}\/[0-9a-f]{64})$/;
const KEEP_MS = 60_000;   // a code taken back stops working within this

let invites = new Set(), readAt = -Infinity;

async function invited(request, env) {
  const code = /^Bearer ([A-Za-z0-9-]{16,100})$/.exec(request.headers.get("authorization") ?? "")?.[1];
  if (!code) return false;
  if (Date.now() - readAt > KEEP_MS) {
    const list = await env.GAMES.get("invites.json");
    invites = new Set(list ? Object.values(await list.json()) : []);
    readAt = Date.now();
  }
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  return invites.has([...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, "0")).join(""));
}

export default {
  async fetch(request, env) {
    if (request.method !== "GET") return new Response("Only GET\n", { status: 405 });
    if (!(await invited(request, env))) return new Response("An invite code is needed\n", { status: 401 });
    const path = FILES.exec(new URL(request.url).pathname)?.[1];
    const file = path && (await env.GAMES.get(path));
    if (!file) return new Response("Not here\n", { status: 404 });
    return new Response(file.body, {
      headers: {
        "content-type": "application/octet-stream",
        "content-length": String(file.size),
        "cache-control": "private, no-store",
      },
    });
  },
};
