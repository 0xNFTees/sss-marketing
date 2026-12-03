// Google Places API (New): clinic lookup and profile details.

export type Candidate = { placeId: string; name: string; address: string };
export type Place = {
  placeId: string;
  name: string;
  address: string;
  lat: number | null;
  lng: number | null;
  phone: string | null;
  website: string | null;
  rating: number | null;
  reviewCount: number;
  latestReviewAt: string | null;
  hoursSet: boolean;
  photoCount: number;
  categories: string[];
};

const BASE = "https://places.googleapis.com/v1";
const DETAIL_FIELDS = [
  "id", "displayName", "formattedAddress", "location", "internationalPhoneNumber", "nationalPhoneNumber",
  "websiteUri", "rating", "userRatingCount", "reviews", "regularOpeningHours", "photos", "types",
].join(",");

export async function searchClinics(name: string, city: string, key: string, f: typeof fetch): Promise<Candidate[]> {
  const res = await f(`${BASE}/places:searchText`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Goog-Api-Key": key,
      "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress",
    },
    body: JSON.stringify({
      textQuery: `${name} ${city}`.trim(),
      includedType: "dentist",
      languageCode: "fr",
      regionCode: "CA",
      pageSize: 3,
    }),
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) throw new Error(`places_search_${res.status}`);
  const j = await res.json();
  // deno-lint-ignore no-explicit-any
  return ((j.places || []) as any[]).slice(0, 3).map((p) => ({
    placeId: String(p.id),
    name: String(p.displayName?.text || ""),
    address: String(p.formattedAddress || ""),
  }));
}

export async function placeDetails(placeId: string, key: string, f: typeof fetch): Promise<Place> {
  const res = await f(`${BASE}/places/${encodeURIComponent(placeId)}?languageCode=fr`, {
    headers: { "X-Goog-Api-Key": key, "X-Goog-FieldMask": DETAIL_FIELDS },
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) throw new Error(`places_details_${res.status}`);
  const p = await res.json();
  // deno-lint-ignore no-explicit-any
  const times = ((p.reviews || []) as any[]).map((r) => String(r.publishTime || "")).filter(Boolean).sort();
  return {
    placeId: String(p.id || placeId),
    name: String(p.displayName?.text || ""),
    address: String(p.formattedAddress || ""),
    lat: typeof p.location?.latitude === "number" ? p.location.latitude : null,
    lng: typeof p.location?.longitude === "number" ? p.location.longitude : null,
    phone: p.internationalPhoneNumber || p.nationalPhoneNumber || null,
    website: p.websiteUri || null,
    rating: typeof p.rating === "number" ? p.rating : null,
    reviewCount: Number(p.userRatingCount || 0),
    latestReviewAt: times.length ? times[times.length - 1] : null,
    hoursSet: !!(p.regularOpeningHours?.weekdayDescriptions?.length || p.regularOpeningHours?.periods?.length),
    photoCount: (p.photos || []).length,
    categories: (p.types || []).map(String),
  };
}
