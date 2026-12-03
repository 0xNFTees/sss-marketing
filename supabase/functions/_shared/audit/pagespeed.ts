// PageSpeed Insights v5: mobile Largest Contentful Paint, in seconds.

export async function mobileSpeed(url: string, key: string, f: typeof fetch): Promise<{ lcpSeconds: number } | null> {
  try {
    const q = new URLSearchParams({ url, strategy: "mobile", category: "performance", key });
    const res = await f(`https://www.googleapis.com/pagespeedonline/v5/runPagespeed?${q}`, {
      signal: AbortSignal.timeout(45000),
    });
    if (!res.ok) return null;
    const j = await res.json();
    const ms = j?.lighthouseResult?.audits?.["largest-contentful-paint"]?.numericValue;
    if (typeof ms !== "number" || !isFinite(ms)) return null;
    return { lcpSeconds: Math.round(ms / 100) / 10 };
  } catch {
    return null;
  }
}
