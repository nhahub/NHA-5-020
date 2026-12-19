export type StoreSlug = 'amazon' | 'noon' | 'dream2000' | 'dubaiphone' | string;

export type CategorySlug =
  | 'mobile_phones'
  | 'tablets'
  | 'laptops'
  | 'desktops'
  | 'monitors'
  | 'tvs'
  | 'wearables'
  | 'styli'
  | string;

export interface CategoryMeta {
  slug: CategorySlug;
  label: string;
  product_count: number;
  offer_count: number;
  match_count: number;
}

export interface MetaData {
  coverage?: Record<string, {checked:number; total:number}>;
  sample?: {
    date: string;
    before: string;
    checked: number;
    changed: number;
    items: (OfferItem & { previous: number | null })[];
  };
  generated_at_utc: string;
  total_products: number;
  total_offers: number;
  total_matches: number;
  total_price_drops: number;
  categories: CategoryMeta[];
}

export interface SearchIndexItem {
  id: string;
  c: CategorySlug;
  b: string;
  m: string;
  p: number | null;
  d: number;
  s: number;
  img: string | null;
}

export interface HotDealItem {
  checked?: string;
  full_id: string;
  match_id: string;
  id_part_1: string;
  category_slug: CategorySlug;
  category: string;
  brand_std: string;
  model_name_std: string;
  name: string;
  store: StoreSlug;
  link: string;
  image_link: string | null;
  original_price: number | null;
  effective_price: number;
  savings: number;
  discount_percent: number;
  match_store_count: number;
  below_market_pct: number | null;
  rate_numeric: number | null;
  number_of_rates: number | null;
  is_verified_badge: boolean;
  is_all_time_low: boolean;
  specs: Record<string, string>;
  deal_score: number;
  global_rank: number;
  category_rank: number;
}

export interface PriceDropItem {
  full_id: string;
  match_id?: string;
  id_part_1: string;
  category_slug: CategorySlug;
  category?: string;
  brand_std?: string;
  model_name_std?: string;
  name: string;
  store: StoreSlug;
  link: string;
  image_link?: string | null;
  previous_price?: number;
  old_price?: number;
  original_price?: number;
  current_price?: number;
  new_price?: number;
  effective_price?: number;
  drop_amount?: number;
  savings?: number;
  drop_pct?: number;
  discount_percent?: number;
  date?: string;
  drop_date?: string;
}

export interface FacetValueItem {
  value: string;
  offers: number;
  products: number;
}

export type CategoryFacets = Record<string, FacetValueItem[]>;
export type FacetsData = Record<string, CategoryFacets>;

export interface CatalogProduct {
  id_part_1: string;
  category_slug: CategorySlug;
  category: string;
  subcategory: string | null;
  brand_name: string;
  model_name: string;
  min_price: number | null;
  max_price: number | null;
  best_discount_percent: number;
  max_savings: number;
  offer_count: number;
  in_stock_count: number;
  store_count: number;
  stores_available: StoreSlug[];
  cheapest_store: StoreSlug | null;
  best_offer_full_id: string | null;
  best_offer_match_id: string | null;
  best_offer_link: string | null;
  hero_image: string | null;
  avg_rating: number | null;
  total_reviews: number | null;
  last_scraped: string | null;
}

export interface OfferItem {
  full_id: string;
  match_id: string;
  id_part_1: string;
  category_slug: CategorySlug;
  category: string;
  subcategory: string | null;
  store: StoreSlug;
  seller: string | null;
  name: string;
  brand_std: string;
  model_name_std: string;
  model_number_std: string | null;
  link: string;
  image_link: string | null;
  original_price: number | null;
  effective_price: number | null;
  discount_percent: number;
  savings: number;
  is_in_stock: boolean;
  availability: string | null;
  rate_numeric: number | null;
  number_of_rates: number | null;
  is_verified_badge: boolean;
  match_store_count: number;
  price_rank_in_match: number | null;
  specs: Record<string, string>;
  scrape_date: string | null;
}

export interface MatchOffer {
  full_id: string;
  store: StoreSlug;
  seller: string | null;
  effective_price: number | null;
  original_price: number | null;
  discount_percent: number;
  is_in_stock: boolean;
  availability: string | null;
  rate_numeric?: number | null;
  number_of_rates?: number | null;
  is_verified_badge?: boolean;
  link: string;
}

export interface MatchGroup {
  match_id: string;
  id_part_1: string;
  category_slug: CategorySlug;
  category: string;
  brand_std: string;
  model_name_std: string;
  sample_name: string;
  store_count: number;
  offer_count: number;
  lowest_price: number;
  highest_price: number;
  avg_price: number;
  price_spread: number;
  price_spread_pct: number;
  cheapest_store: StoreSlug;
  cheapest_link: string;
  hero_image: string | null;
  specs: Record<string, string>;
  offers: MatchOffer[];
}

export type PriceHistoryPoint = [string, number];
export type PriceHistoryMap = Record<string, PriceHistoryPoint[]>;

export interface StoreCompetitivenessRow {
  store: StoreSlug;
  category_slug: CategorySlug;
  category: string;
  total_offers: number;
  in_stock_offers: number;
  in_stock_rate_pct: number;
  avg_price: number;
  avg_discount_pct: number;
  avg_rating: number | null;
  matched_offers: number;
  price_wins: number;
  price_win_rate_pct: number | null;
}

export interface CategoryBrandSummaryRow {
  category_slug: CategorySlug;
  category: string;
  brand_std: string;
  distinct_models: number;
  total_offers: number;
  store_count: number;
  min_price: number;
  median_price: number;
  max_price: number;
  avg_discount_pct: number;
}

export interface AnalyticsData {
  store_competitiveness: StoreCompetitivenessRow[];
  category_brand_summary: CategoryBrandSummaryRow[];
}
