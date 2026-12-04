// GIF wall: anyone with the link can post a GIF; everyone sees them.
// GET  /api/gifs            -> list of {id, name, at}
// GET  /api/gifs?id=<id>    -> the GIF bytes
// POST /api/gifs            -> multipart form {name, file}
// DELETE /api/gifs?id=<id>  -> needs header x-admin-key = ADMIN_KEY env var
import { getStore } from "@netlify/blobs";

const MAX_BYTES = 4 * 1024 * 1024; // keep under Netlify's 6 MB request limit
const ALLOWED_HOSTS = ["giphy.com", "tenor.com", "tenor.googleapis.com"];
const TYPES = { "image/gif": "gif", "image/webp": "webp", "image/png": "png", "image/jpeg": "jpg" };

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

const clean = (s, n) => String(s ?? "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, n);

export default async (req) => {
  const store = getStore({ name: "gif-wall", consistency: "strong" });
  const url = new URL(req.url);
  const id = url.searchParams.get("id");

  if (req.method === "GET" && id) {
    const res = await store.getWithMetadata(id, { type: "arrayBuffer" });
    if (!res) return new Response("Not found", { status: 404 });
    return new Response(res.data, {
      headers: {
        "content-type": res.metadata.type || "image/gif",
        "cache-control": "public, max-age=31536000, immutable",
        "x-content-type-options": "nosniff",
        "content-security-policy": "default-src 'none'",
      },
    });
  }

  if (req.method === "GET") {
    const { blobs } = await store.list();
    const items = await Promise.all(
      blobs.map(async (b) => {
        const m = await store.getMetadata(b.key);
        return m ? { id: b.key, name: m.metadata.name, at: m.metadata.at } : null;
      })
    );
    return json(items.filter(Boolean).sort((a, b) => b.at - a.at));
  }

  if (req.method === "POST") {
    let form;
    try { form = await req.formData(); } catch { return json({ error: "Bad upload" }, 400); }
    const name = clean(form.get("name"), 60);
    if (!name) return json({ error: "Please add your name" }, 400);

    let buf, type;
    const file = form.get("file");
    const link = typeof form.get("url") === "string" ? form.get("url").trim() : "";
    if (file && typeof file !== "string") {
      if (!TYPES[file.type]) return json({ error: "Only GIF, WebP, PNG or JPG files" }, 400);
      if (file.size > MAX_BYTES) return json({ error: "File is too big (max 4 MB)" }, 413);
      buf = await file.arrayBuffer();
      type = file.type;
    } else if (link) {
      // GIFs picked from a phone keyboard (Gboard / iOS) arrive as Giphy or Tenor links
      let u;
      try { u = new URL(link); } catch { return json({ error: "That link isn't a GIF" }, 400); }
      if (u.protocol !== "https:" || !ALLOWED_HOSTS.some((h) => u.hostname === h || u.hostname.endsWith("." + h)))
        return json({ error: "Only Giphy or Tenor GIF links are supported" }, 400);
      let r;
      try { r = await fetch(u, { redirect: "follow", signal: AbortSignal.timeout(10000) }); } catch { return json({ error: "Couldn't fetch that GIF" }, 502); }
      if (!r.ok) return json({ error: "Couldn't fetch that GIF" }, 502);
      type = (r.headers.get("content-type") || "").split(";")[0].trim();
      if (!TYPES[type]) return json({ error: "That link isn't a GIF" }, 400);
      if (Number(r.headers.get("content-length") || 0) > MAX_BYTES) return json({ error: "That GIF is too big (max 4 MB)" }, 413);
      buf = await r.arrayBuffer();
      if (buf.byteLength > MAX_BYTES) return json({ error: "That GIF is too big (max 4 MB)" }, 413);
    } else {
      return json({ error: "Please choose a GIF" }, 400);
    }

    // check magic bytes so only real images are stored
    const b = new Uint8Array(buf.slice(0, 12));
    const isGif = b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46;
    const isPng = b[0] === 0x89 && b[1] === 0x50;
    const isJpg = b[0] === 0xff && b[1] === 0xd8;
    const isWebp = b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50;
    if (!(isGif || isPng || isJpg || isWebp)) return json({ error: "That file isn't an image" }, 400);
    const at = Date.now();
    const key = `${at}-${crypto.randomUUID().slice(0, 8)}`;
    await store.set(key, buf, { metadata: { name, at, type } });
    return json({ id: key, name, at }, 201);
  }

  if (req.method === "DELETE" && id) {
    const admin = process.env.ADMIN_KEY;
    if (!admin || req.headers.get("x-admin-key") !== admin) return json({ error: "Not allowed" }, 403);
    await store.delete(id);
    return json({ deleted: true });
  }

  return json({ error: "Method not allowed" }, 405);
};

export const config = { path: "/api/gifs" };
