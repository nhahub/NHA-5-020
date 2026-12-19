import type {
  AnalyticsData,
  CatalogProduct,
  FacetsData,
  HotDealItem,
  MatchGroup,
  MetaData,
  OfferItem,
  PriceDropItem,
  PriceHistoryMap,
  SearchIndexItem,
} from '../types/data';

/**
 * In-memory Promise cache so static JSON files are fetched at most once
 * per browser session across route changes and component mounts.
 * Transient or aborted fetches are evicted immediately and retried so failed
 * requests never poison the session cache.
 */
let cachedAt = Date.now();
const promiseCache = new Map<string, Promise<unknown>>();

function getDataUrl(relativePath: string): string {
  const base = import.meta.env.BASE_URL || './';
  const normalizedBase = base.endsWith('/') ? base : `${base}/`;
  const cleanRel = relativePath.replace(/^\/+/, '');
  return `${normalizedBase}data/${cleanRel}`;
}

interface FetchOptions<T> {
  allow404Fallback?: T;
  retries?: number;
}

async function fetchWithRetry(url: string, retries: number): Promise<Response> {
  let lastError: unknown;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(url);
      return res;
    } catch (err) {
      lastError = err;
      if (attempt < retries) {
        await new Promise((r) => setTimeout(r, 150 * (attempt + 1)));
      }
    }
  }
  throw lastError;
}

async function fetchCachedJson<T>(relativePath: string, options: FetchOptions<T> = {}): Promise<T> {
  if (Date.now() - cachedAt > 300000) {
    promiseCache.clear();
    cachedAt = Date.now();
  }
  const existing = promiseCache.get(relativePath) as Promise<T> | undefined;
  if (existing) {
    return existing;
  }

  const { allow404Fallback, retries = 2 } = options;

  const request = (async (): Promise<T> => {
    try {
      const response = await fetchWithRetry(getDataUrl(relativePath), retries);
      if (!response.ok) {
        if (response.status === 404 && allow404Fallback !== undefined) {
          return allow404Fallback;
        }
        throw new Error(`Failed to fetch ${relativePath}: HTTP ${response.status}`);
      }

      const contentType = response.headers.get('content-type') || '';
      if (contentType.includes('text/html')) {
        if (allow404Fallback !== undefined) {
          return allow404Fallback;
        }
        throw new Error(`Unexpected HTML response for ${relativePath}`);
      }

      return (await response.json()) as T;
    } catch (err) {
      // Always evict rejected promises so subsequent navigations retry cleanly
      promiseCache.delete(relativePath);
      if (allow404Fallback !== undefined) {
        return allow404Fallback;
      }
      throw err;
    }
  })();

  promiseCache.set(relativePath, request);
  return request;
}

export function fetchMeta(): Promise<MetaData> {
  return fetchCachedJson<MetaData>('meta.json');
}

export function fetchSearchIndex(): Promise<SearchIndexItem[]> {
  return fetchCachedJson<SearchIndexItem[]>('search_index.json');
}

export function fetchHotDeals(): Promise<HotDealItem[]> {
  return fetchCachedJson<HotDealItem[]>('hot_deals.json');
}

export function fetchPriceDrops(): Promise<PriceDropItem[]> {
  return fetchCachedJson<PriceDropItem[]>('price_drops.json', { allow404Fallback: [] });
}

export function fetchFacets(): Promise<FacetsData> {
  return fetchCachedJson<FacetsData>('facets.json');
}

export function fetchAnalytics(): Promise<AnalyticsData> {
  return fetchCachedJson<AnalyticsData>('analytics.json');
}

export function fetchCatalog(categorySlug: string): Promise<CatalogProduct[]> {
  return fetchCachedJson<CatalogProduct[]>(`catalog/${categorySlug}.json`);
}

export function fetchOffers(categorySlug: string): Promise<OfferItem[]> {
  return fetchCachedJson<OfferItem[]>(`offers/${categorySlug}.json`);
}

/**
 * Fetches cross-store exact SKU matches for a category.
 * Categories without cross-store matches (e.g., `desktops` where match_count === 0)
 * may not have a file in `public/data/matches/`. Checks meta first to avoid
 * unnecessary 404 requests and also falls back cleanly to `[]` on any 404/fetch failure.
 */
export async function fetchMatches(categorySlug: string): Promise<MatchGroup[]> {
  try {
    const meta = await fetchMeta();
    const catMeta = meta.categories.find((c) => c.slug === categorySlug);
    if (catMeta && catMeta.match_count === 0) {
      return [];
    }
  } catch {
    // Proceed to direct fetch with [] fallback if meta fails
  }
  return fetchCachedJson<MatchGroup[]>(`matches/${categorySlug}.json`, {
    allow404Fallback: [],
    retries: 0,
  });
}

export async function fetchPriceHistory(category?: string): Promise<PriceHistoryMap> {
  if (category && /^[a-z_]+$/.test(category)) {
    const history = await fetchCachedJson<PriceHistoryMap | null>('history/'+category+'.json', {allow404Fallback:null, retries:0});
    if (history) return history;
  }
  return fetchCachedJson<PriceHistoryMap>('history/price_history.json');
}
