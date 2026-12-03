// Google Maps ranking around the clinic, from DataForSEO's Maps SERP (live).

export type Ranked = { name: string; placeId: string | null; rating: number | null; reviewCount: number | null };
export type Ranking = {
  status: "ok" | "unavailable";
  position: number | null;
  above: Ranked[];
  paidOnName: boolean | null;
};

const UNAVAILABLE: Ranking = { status: "unavailable", position: null, above: [], paidOnName: null };

export async function mapsRanking(
  query: string, lat: number, lng: number, placeId: string,
  creds: { login: string; password: string }, f: typeof fetch,
): Promise<Ranking> {
  try {
    const res = await f("https://api.dataforseo.com/v3/serp/google/maps/live/advanced", {
      method: "POST",
      headers: {
        "Authorization": "Basic " + btoa(`${creds.login}:${creds.password}`),
        "Content-Type": "application/json",
      },
      body: JSON.stringify([{
        keyword: query,
        location_coordinate: `${lat},${lng},14z`,
        language_code: query.startsWith("dentist ") ? "en" : "fr",
        depth: 20,
      }]),
      signal: AbortSignal.timeout(60000),
    });
    if (!res.ok) return UNAVAILABLE;
    const j = await res.json();
    const task = j?.tasks?.[0];
    if (!task || task.status_code !== 20000) return UNAVAILABLE;
    // deno-lint-ignore no-explicit-any
    const items = ((task.result?.[0]?.items || []) as any[])
      .filter((i) => i.type === "maps_search")
      .sort((a, b) => (a.rank_absolute ?? 0) - (b.rank_absolute ?? 0));
    const list: Ranked[] = items.map((i) => ({
      name: String(i.title || ""),
      placeId: i.place_id ? String(i.place_id) : null,
      rating: typeof i.rating?.value === "number" ? i.rating.value : null,
      reviewCount: typeof i.rating?.votes_count === "number" ? i.rating.votes_count : null,
    }));
    const idx = list.findIndex((r) => r.placeId === placeId);
    if (idx === -1) return { status: "ok", position: null, above: list.slice(0, 3), paidOnName: null };
    return { status: "ok", position: idx + 1, above: list.slice(Math.max(0, idx - 3), idx), paidOnName: null };
  } catch {
    return UNAVAILABLE;
  }
}
