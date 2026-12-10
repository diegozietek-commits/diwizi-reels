// Contact form receiver for this site. Runs on Cloudflare with the static pages; only /api/lead reaches this code.
//
// POST /api/lead   the form posts here (same origin). The submission is first saved in the LEADS store (Workers KV)
//                  and then sent to the owner's inbox through Cloudflare Email Routing. If the email fails, the saved
//                  copy stays marked as unsent and is retried every hour (cron) and on each health check.
// GET  /api/lead   health for the daily check: {"ready","storage","email","pending","stuck"}. Counts only, no data.
//
// Why it exists: until December 2026 the form posted from the visitor's browser straight to a script on another
// host, which then started answering those posts with an anti-bot challenge, and every enquiry was lost without notice.
//
// Set by the owner in the Cloudflare dashboard, never in this public repo:
//   secret LEAD_TO = the inbox that receives the enquiries (a verified Email Routing destination address).
// From wrangler.jsonc: LEADS (KV), LEAD_EMAIL (send_email), LEAD_FROM (sender on a domain with Email Routing).
import { EmailMessage } from "cloudflare:email";

const MAX_BYTES = 100000;
const KEEP_SECONDS = 90 * 24 * 3600; // saved copies delete themselves after 90 days
const STUCK_MS = 2 * 3600 * 1000;    // an unsent copy older than this makes the health check fail
const FLUSH_MAX = 10;
const EMAIL_RE = /^[^\s<>"',;:()[\]\\@]{1,64}@[A-Za-z0-9.-]{1,180}\.[A-Za-z]{2,}$/;
const JSON_HEADERS = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" };

const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: JSON_HEADERS });
const ascii = (s) => String(s).replace(/[^\x20-\x7E]/g, "?").replace(/["\\<>]/g, "");

function b64(text) {
  let bin = "";
  for (const b of new TextEncoder().encode(text)) bin += String.fromCharCode(b);
  return btoa(bin);
}

function emailReady(env) {
  return !!(env.LEAD_EMAIL && env.LEAD_TO && env.LEAD_FROM);
}

async function sendLead(env, lead) {
  if (!emailReady(env)) throw new Error("email not configured");
  const f = lead.fields;
  const first = ["name", "email", "phone", "website", "budget", "need", "platforms", "page"];
  const rest = Object.keys(f).filter((k) => !first.includes(k) && k !== "message" && k !== "subject");
  const body = [
    `New enquiry from the form on ${lead.site}`,
    `Received: ${lead.ts} (UTC)`,
    "",
    ...first.concat(rest).filter((k) => f[k]).map((k) => `${k}: ${f[k]}`),
    "",
    "message:",
    f.message,
    "",
    "Reply to this email to answer the sender.",
  ].join("\r\n");
  const raw = [
    `From: "${ascii(lead.site)} form" <${env.LEAD_FROM}>`,
    `To: <${env.LEAD_TO}>`,
    `Reply-To: <${f.email}>`,
    `Subject: ${ascii(`Website form, ${lead.site}: ${f.name}`).slice(0, 120)}`,
    `Message-ID: <${crypto.randomUUID()}@${env.LEAD_FROM.split("@")[1]}>`,
    `Date: ${new Date().toUTCString().replace("GMT", "+0000")}`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64",
    "",
    b64(body).replace(/(.{76})/g, "$1\r\n"),
  ].join("\r\n");
  await env.LEAD_EMAIL.send(new EmailMessage(env.LEAD_FROM, env.LEAD_TO, raw));
}

const save = (env, key, lead, sent) =>
  env.LEADS.put(key, JSON.stringify(lead), { expirationTtl: KEEP_SECONDS, metadata: { sent, ts: Date.parse(lead.ts) } });

async function unsent(env) {
  const out = [];
  let cursor;
  do {
    const page = await env.LEADS.list({ prefix: "lead:", cursor });
    for (const k of page.keys) if (!(k.metadata && k.metadata.sent)) out.push(k);
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  return out;
}

// Sends saved copies that have not reached the inbox yet. Stops at the first failure and tries again next time.
async function flush(env) {
  if (!env.LEADS || !emailReady(env)) return;
  for (const k of (await unsent(env)).slice(0, FLUSH_MAX)) {
    const raw = await env.LEADS.get(k.name);
    if (!raw) continue;
    const lead = JSON.parse(raw);
    try {
      await sendLead(env, lead);
    } catch (e) {
      console.log("saved enquiry not sent yet: " + ((e && e.message) || e));
      return;
    }
    await save(env, k.name, lead, true);
  }
}

async function receive(request, env, ctx, url) {
  if ((request.headers.get("Origin") || "") !== url.origin) return json({ success: false, message: "Forbidden." }, 403);
  if (Number(request.headers.get("Content-Length") || 0) > MAX_BYTES) return json({ success: false, message: "Message too long." }, 413);
  let form;
  try {
    form = await request.formData();
  } catch (e) {
    return json({ success: false, message: "The form could not be read." }, 400);
  }
  const f = {};
  let n = 0;
  for (const [k, v] of form) {
    if (typeof v !== "string" || !/^[\w -]{1,40}$/.test(k) || ++n > 30) continue;
    const val = v.trim().slice(0, 5000);
    if (val) f[k] = f[k] ? f[k] + ", " + val : val;
  }
  if (f.botcheck) return json({ success: true }); // honeypot: bots get a polite yes and nothing is kept
  delete f.from_name;
  if (!f.name || !f.message) return json({ success: false, message: "Name and message are required." }, 422);
  if (!EMAIL_RE.test(f.email || "")) return json({ success: false, message: "A valid email address is required." }, 422);

  const lead = { site: url.host, ts: new Date().toISOString(), fields: f };
  const key = `lead:${lead.ts}:${crypto.randomUUID().slice(0, 8)}`;
  let stored = false;
  let emailed = false;
  if (env.LEADS) {
    try {
      await save(env, key, lead, false);
      stored = true;
    } catch (e) {
      console.log("enquiry not saved: " + ((e && e.message) || e));
    }
  }
  try {
    await sendLead(env, lead);
    emailed = true;
  } catch (e) {
    console.log("enquiry email not sent: " + ((e && e.message) || e));
  }
  if (stored && emailed) ctx.waitUntil(save(env, key, lead, true));
  // "relay_" tells the page that nothing was kept here, so it can try its fallbacks.
  if (!stored && !emailed) return json({ success: false, message: "relay_unavailable" }, 502);
  return json({ success: true, stored, emailed });
}

async function health(env, ctx, url) {
  const cacheKey = new Request(url.origin + "/api/lead");
  const hit = await caches.default.match(cacheKey);
  if (hit) return hit;
  const status = { ready: false, storage: !!env.LEADS, email: emailReady(env), pending: 0, stuck: 0 };
  if (status.storage) {
    try {
      await flush(env);
      const list = await unsent(env);
      status.pending = list.length;
      status.stuck = list.filter((k) => Date.now() - ((k.metadata && k.metadata.ts) || 0) > STUCK_MS).length;
    } catch (e) {
      status.storage = false;
    }
  }
  status.ready = status.storage && status.email;
  // Cached for ten minutes so that the public address cannot be used to burn through the store's daily limits.
  const res = new Response(JSON.stringify(status), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=600" } });
  ctx.waitUntil(caches.default.put(cacheKey, res.clone()));
  return res;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname !== "/api/lead") return env.ASSETS.fetch(request);
    if (request.method === "POST") return receive(request, env, ctx, url);
    if (request.method === "GET") return health(env, ctx, url);
    return json({ success: false, message: "Use POST." }, 405);
  },
  async scheduled(event, env, ctx) {
    ctx.waitUntil(flush(env));
  },
};
