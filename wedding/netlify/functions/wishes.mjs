// Shared guestbook. GET -> list, POST {name, msg} -> add.
// DELETE ?id= with x-admin-key header removes one.
import { getStore } from "@netlify/blobs";
// Wishes guests had already left on the original ChungDoi card, copied over once with their original times.
import imported from "./imported-wishes.mjs";
const IMPORT_MARK = `chungdoi-import-${imported.length}`;

async function importOnce(store) {
  const meta = getStore({ name: "wishes-meta", consistency: "strong" });
  if (await meta.get(IMPORT_MARK)) return;
  // fixed keys, so running this twice can never create duplicates
  await Promise.all(imported.map(({ key, name, msg, at }) => store.setJSON(key, { name, msg, at })));
  await meta.set(IMPORT_MARK, String(Date.now()));
}

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const clean = (s, n) => String(s ?? "").replace(/[\u0000-\u0009\u000b-\u001f]/g, " ").trim().slice(0, n);

export default async (req) => {
  const store = getStore({ name: "wishes", consistency: "strong" });
  const url = new URL(req.url);

  if (req.method === "GET") {
    await importOnce(store);
    const { blobs } = await store.list();
    const items = await Promise.all(blobs.map((b) => store.get(b.key, { type: "json" }).then((v) => v && { id: b.key, ...v })));
    return json(items.filter(Boolean).sort((a, b) => b.at - a.at));
  }

  if (req.method === "POST") {
    let body;
    try { body = await req.json(); } catch { return json({ error: "Bad request" }, 400); }
    const name = clean(body.name, 60), msg = clean(body.msg, 500);
    if (!name || !msg) return json({ error: "Name and wishes are required" }, 400);
    const at = Date.now();
    const key = `${at}-${crypto.randomUUID().slice(0, 8)}`;
    await store.setJSON(key, { name, msg, at });
    return json({ id: key, name, msg, at }, 201);
  }

  if (req.method === "DELETE") {
    const admin = process.env.ADMIN_KEY;
    if (!admin || req.headers.get("x-admin-key") !== admin) return json({ error: "Not allowed" }, 403);
    await store.delete(url.searchParams.get("id") || "");
    return json({ deleted: true });
  }

  return json({ error: "Method not allowed" }, 405);
};

export const config = { path: "/api/wishes" };
