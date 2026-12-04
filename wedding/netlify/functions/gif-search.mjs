// GIF search for the GIF wall's picker (like the GIF button in Messenger).
// GET ?q=party&offset=0 -> [{ id, thumb, url, w, h }] (36 at a time); with no q it returns wedding GIFs.
// Needs a free GIPHY API key in the Netlify env var GIPHY_API_KEY (developers.giphy.com).
const json = (body, status = 200, cache = "no-store") =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": cache } });

export default async (req) => {
  const key = process.env.GIPHY_API_KEY;
  if (!key) return json({ error: "GIF search isn't set up yet." }, 503);
  const params = new URL(req.url).searchParams;
  // an empty search opens on wedding GIFs rather than random trending ones
  const q = (params.get("q") || "").trim().slice(0, 50) || "wedding celebration";
  const offset = String(Math.min(Math.max(parseInt(params.get("offset") || "0", 10) || 0, 0), 450));
  const api = new URL("https://api.giphy.com/v1/gifs/search");
  api.search = new URLSearchParams({ api_key: key, q, lang: "en", limit: "36", offset, rating: "pg" });
  try {
    const r = await fetch(api, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) return json({ error: "GIF search is busy — try again." }, 502);
    const { data = [] } = await r.json();
    const items = data
      .map((g) => {
        const thumb = g.images?.fixed_width_small || g.images?.fixed_width;
        const full = g.images?.downsized || g.images?.fixed_height;
        return thumb?.url && full?.url && { id: g.id, thumb: thumb.url, url: full.url, w: +thumb.width || 100, h: +thumb.height || 100 };
      })
      .filter(Boolean);
    return json(items, 200, "public, max-age=300");
  } catch {
    return json({ error: "GIF search is busy — try again." }, 502);
  }
};

export const config = { path: "/api/gif-search" };
