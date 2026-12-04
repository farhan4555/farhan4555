// GIF search for the GIF wall's picker (like the GIF button in Messenger).
// GET ?q=party -> [{ id, thumb, url, w, h }]; with no q it returns trending GIFs.
// Needs a free GIPHY API key in the Netlify env var GIPHY_API_KEY (developers.giphy.com).
const json = (body, status = 200, cache = "no-store") =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": cache } });

export default async (req) => {
  const key = process.env.GIPHY_API_KEY;
  if (!key) return json({ error: "GIF search isn't set up yet." }, 503);
  const q = (new URL(req.url).searchParams.get("q") || "").trim().slice(0, 50);
  const api = new URL(q ? "https://api.giphy.com/v1/gifs/search" : "https://api.giphy.com/v1/gifs/trending");
  api.search = new URLSearchParams({ api_key: key, limit: "24", rating: "pg", ...(q && { q, lang: "en" }) });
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
