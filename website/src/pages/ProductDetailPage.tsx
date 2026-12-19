import React, { useEffect, useMemo, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import {
  ArrowUpRight,
  Award,
  CheckCircle2,
  ChevronRight,
  Info,
  Layers,
  ShieldCheck,
  Star,
  TrendingUp,
} from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { usePreferences } from '../context/PreferencesContext';
import {
  fetchCatalog,
  fetchMatches,
  fetchOffers,
  fetchPriceHistory,
} from '../services/dataService';
import type {
  CatalogProduct,
  MatchGroup,
  OfferItem,
  PriceHistoryMap,
} from '../types/data';
import {
  formatPrice,
  formatSpecValue,
  getCategoryLabel,
  getFacetLabel,
  getStoreLabel,
} from '../utils/formatters';
import { ProductImage } from '../components/common/ProductImage';
import { StoreBadge } from '../components/common/StoreBadge';

const STORE_LINE_COLORS: Record<string, string> = {
  amazon: '#F59E0B',
  noon: '#EAB308',
  dream2000: '#F43F5E',
  dubaiphone: '#0EA5E9',
};

function buildVariantLabel(specs: Record<string, string> | undefined, lang: 'en' | 'ar'): string {
  if (!specs) return lang === 'ar' ? 'إصدار قياسي' : 'Standard';
  const keys = ['cpu', 'ram', 'storage', 'screen_size', 'network', 'color', 'base_color'];
  const parts: string[] = [];
  const seen = new Set<string>();

  for (const k of keys) {
    if (k === 'base_color' && specs.color) continue;
    const raw = specs[k];
    if (raw && raw !== 'not_applicable') {
      const formatted = formatSpecValue(k, raw, lang);
      if (!seen.has(formatted.toLowerCase())) {
        seen.add(formatted.toLowerCase());
        parts.push(formatted);
      }
    }
  }
  return parts.length > 0 ? parts.join(' • ') : lang === 'ar' ? 'إصدار قياسي' : 'Standard';
}

export const ProductDetailPage: React.FC = () => {
  const { categorySlug = 'mobile_phones', idPart1 = '' } = useParams<{
    categorySlug: string;
    idPart1: string;
  }>();
  const decodedId = decodeURIComponent(idPart1);
  const { lang, theme, t } = usePreferences();

  const [catalogItem, setCatalogItem] = useState<CatalogProduct | null>(null);
  const [productOffers, setProductOffers] = useState<OfferItem[]>([]);
  const [productMatches, setProductMatches] = useState<MatchGroup[]>([]);
  const [priceHistory, setPriceHistory] = useState<PriceHistoryMap>({});
  const [selectedMatchId, setSelectedMatchId] = useState<string>('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setSelectedMatchId('all');

    Promise.all([
      fetchCatalog(categorySlug),
      fetchOffers(categorySlug),
      fetchMatches(categorySlug),
      fetchPriceHistory(categorySlug).catch(()=>({})),
    ])
      .then(([catList, offersList, matchesList, historyMap]) => {
        if (!active) return;
        const foundCat = catList.find((c) => c.id_part_1 === decodedId) || null;
        const matchingOffers = offersList.filter((o) => o.id_part_1 === decodedId);
        const matchingGroups = matchesList.filter((m) => m.id_part_1 === decodedId);

        setCatalogItem(foundCat);
        setProductOffers(matchingOffers);
        setProductMatches(matchingGroups);
        setPriceHistory(historyMap);
      })
      .catch((err) => {
        console.error('Error loading product detail:', err);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [categorySlug, decodedId]);

  useEffect(() => {
    let active = true;
    const refresh = () => {
      if (document.visibilityState !== 'visible') return;
      fetchPriceHistory(categorySlug).then(data => {
        if (active) setPriceHistory(data);
      }).catch(() => {});
    };
    const timer = window.setInterval(refresh, 305000);
    document.addEventListener('visibilitychange',refresh);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange',refresh);
    };
  },[categorySlug]);

  // Group offers by match_id for configuration switching
  const variantGroups = useMemo(() => {
    const map = new Map<
      string,
      {
        matchId: string;
        label: string;
        offers: OfferItem[];
        lowestPrice: number | null;
        storeCount: number;
      }
    >();

    for (const off of productOffers) {
      const mid = off.match_id || off.full_id;
      let entry = map.get(mid);
      if (!entry) {
        entry = {
          matchId: mid,
          label: buildVariantLabel(off.specs, lang),
          offers: [],
          lowestPrice: null,
          storeCount: 0,
        };
        map.set(mid, entry);
      }
      entry.offers.push(off);
      if (off.is_in_stock && off.effective_price !== null) {
        if (entry.lowestPrice === null || off.effective_price < entry.lowestPrice) {
          entry.lowestPrice = off.effective_price;
        }
      }
    }

    for (const entry of map.values()) {
      entry.storeCount = new Set(entry.offers.map((o) => o.store)).size;
      if (entry.lowestPrice === null) {
        for (const o of entry.offers) {
          if (o.effective_price !== null && (entry.lowestPrice === null || o.effective_price < entry.lowestPrice)) {
            entry.lowestPrice = o.effective_price;
          }
        }
      }
    }

    return Array.from(map.values()).sort((a, b) => {
      if (b.storeCount !== a.storeCount) return b.storeCount - a.storeCount;
      const pa = a.lowestPrice ?? Number.POSITIVE_INFINITY;
      const pb = b.lowestPrice ?? Number.POSITIVE_INFINITY;
      return pa - pb;
    });
  }, [productOffers, lang]);

  const [todayOnly, setTodayOnly] = useState(false);
  const [today, setToday] = useState(() => new Date().toISOString().slice(0, 10));
  useEffect(() => {
    const timer = window.setInterval(() => setToday(new Date().toISOString().slice(0, 10)), 60000);
    return () => window.clearInterval(timer);
  }, []);
  // Filtered & Sorted Offers for Cross-Store Comparison Table
  const displayedOffers = useMemo(() => {
    const subset =
      selectedMatchId === 'all'
        ? [...productOffers]
        : productOffers.filter((o) => o.match_id === selectedMatchId);

    subset.sort((a, b) => {
      // 1. In-stock with valid price first
      const aReady = a.is_in_stock && a.effective_price !== null ? 1 : 0;
      const bReady = b.is_in_stock && b.effective_price !== null ? 1 : 0;
      if (bReady !== aReady) return bReady - aReady;

      // 2. Any valid price next
      const pa = a.effective_price ?? Number.POSITIVE_INFINITY;
      const pb = b.effective_price ?? Number.POSITIVE_INFINITY;
      return pa - pb;
    });

    return subset;
  }, [productOffers, selectedMatchId]);

  const tableOffers = useMemo(() => todayOnly
    ? displayedOffers.filter(o => o.scrape_date?.slice(0,10) === today && o.effective_price !== null)
    : displayedOffers, [todayOnly, today, displayedOffers]);
  const bestOffer = useMemo(() => {
    return (
      displayedOffers.find((o) => o.is_in_stock && o.effective_price !== null) ||
      displayedOffers.find((o) => o.effective_price !== null) ||
      displayedOffers[0] ||
      null
    );
  }, [displayedOffers]);

  const highestPricedOfferValue = useMemo(() => {
    let max = 0;
    for (const o of tableOffers) {
      if (o.effective_price !== null && o.effective_price > max) {
        max = o.effective_price;
      }
    }
    return max;
  }, [tableOffers]);

  // Merged specifications for active configuration
  const mergedSpecs = useMemo(() => {
    const result: Record<string, string> = {};
    for (const o of displayedOffers) {
      if (!o.specs) continue;
      for (const [k, v] of Object.entries(o.specs)) {
        if (v && v !== 'not_applicable' && !result[k]) {
          result[k] = v;
        }
      }
    }
    return Object.entries(result);
  }, [displayedOffers]);

  // Keep each trace tied to an individual store variant.
  const [params] = useSearchParams();
  const pinned = params.get('offer') || '';
  const [trace, setTrace] = useState(pinned);
  useEffect(() => {
    if (loading || !pinned) return;
    const frame = requestAnimationFrame(() => document.getElementById('history')?.scrollIntoView({block:'center'}));
    return () => cancelAnimationFrame(frame);
  }, [loading, pinned]);
  const [windowDays, setWindowDays] = useState(90);
  const series = useMemo(() => displayedOffers.map(offer => {
    const points = (priceHistory[offer.full_id] || []).flatMap(([stamp, value]) => {
      const time = Date.parse(stamp.length === 10 ? stamp+'T00:00:00Z' : /(Z|[+-]\d\d:\d\d)$/.test(stamp) ? stamp : stamp+'Z');
      return Number.isFinite(time) && value > 0 && time >= Date.parse(today)-(windowDays-1)*86400000 ? [{time,value,exact:stamp.length>10}] : [];
    });
    return {offer, points};
  }).filter(s => s.points.length).sort((a,b) =>
    b.points.length-a.points.length || b.points[b.points.length-1].time-a.points[a.points.length-1].time
  ), [displayedOffers, priceHistory, windowDays, today]);
  const activeTrace = series.find(s => s.offer.full_id === trace);
  const chartModel = useMemo(() => {
    const stores = new Set<string>();
    const group = activeTrace ? [activeTrace] : series.filter(({offer})=>{
      if(stores.has(offer.store)) return false;
      stores.add(offer.store);
      return true;
    });
    const byTime = new Map<number, Record<string,number>>();
    group.forEach(({points},i)=>points.forEach(({time,value})=>{
      const row = byTime.get(time) || {time};
      row['price'+i]=value;
      byTime.set(time,row);
    }));
    return {
      seriesOffers: group.map(s=>s.offer),
      rows: Array.from(byTime.values()).sort((a,b)=>a.time-b.time),
      isSinglePointBaseline: group.every(s=>s.points.length===1),
      group,
      hasTime: new Set(group.flatMap(item=>item.points.filter(p=>p.exact).map(p=>p.time))),
    };
  }, [activeTrace,series]);
  const labelDate = (value:number, clock=false) => new Date(value).toLocaleString(lang==='ar'?'ar-EG':'en-GB',{
    day:'numeric',month:'short',timeZone:'UTC',...(clock ? {hour:'2-digit',minute:'2-digit'} : {})
  });

  const brandDisplay =
    catalogItem?.brand_name ||
    (bestOffer ? formatSpecValue('brand', bestOffer.brand_std, lang) : '');
  const modelDisplay =
    catalogItem?.model_name || bestOffer?.model_name_std || decodedId.replace(/_/g, ' ');
  const heroImg = bestOffer?.image_link || catalogItem?.hero_image || null;
  const uniqueStoresCount = useMemo(
    () => new Set(productOffers.map((o) => o.store)).size,
    [productOffers]
  );

  useEffect(() => {
    if (brandDisplay || modelDisplay) {
      document.title = `${brandDisplay} ${modelDisplay} — ${t('brandName')}`;
    }
  }, [brandDisplay, modelDisplay, t]);

  const categoryTitle = getCategoryLabel(categorySlug, lang);

  if (loading) {
    return (
      <div className="dh-container py-8 space-y-6">
        <div className="dh-card h-80 animate-pulse" />
        <div className="dh-card h-64 animate-pulse" />
      </div>
    );
  }

  if (!catalogItem && productOffers.length === 0) {
    return (
      <div className="dh-container py-14 text-center space-y-4">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          {lang === 'ar' ? 'لم يتم العثور على المنتج' : 'Product Not Found'}
        </h1>
        <Link to={`/category/${categorySlug}`} className="dh-btn-primary">
          {t('backToCategory')} {categoryTitle}
        </Link>
      </div>
    );
  }

  return (
    <div className="dh-container py-6 sm:py-8 space-y-8">
      {/* Breadcrumb */}
      <nav
        className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400"
        aria-label="Breadcrumb"
      >
        <Link to="/" className="hover:text-brand-600 dark:hover:text-brand-400">
          {t('home')}
        </Link>
        <ChevronRight className="w-3.5 h-3.5 rtl:rotate-180" />
        <Link
          to={`/category/${categorySlug}`}
          className="hover:text-brand-600 dark:hover:text-brand-400"
        >
          {categoryTitle}
        </Link>
        <ChevronRight className="w-3.5 h-3.5 rtl:rotate-180" />
        <span dir="auto" className="font-semibold text-slate-800 dark:text-slate-200 truncate max-w-xs bidi-isolate">
          {brandDisplay} {modelDisplay}
        </span>
      </nav>

      {/* Product Hero Summary Card */}
      <section className="dh-card p-5 sm:p-7">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Hero Image */}
          <div className="lg:col-span-5">
            <ProductImage
              src={heroImg}
              alt={`${brandDisplay} ${modelDisplay}`}
              categorySlug={categorySlug}
              className="h-72 sm:h-80 w-full border border-slate-100 dark:border-obsidian-700/80"
            />
          </div>

          {/* Product Details + Best Price Summary + Variant Selector */}
          <div className="lg:col-span-7 space-y-5">
            <div>
              <div className="flex flex-wrap items-center gap-2 mb-2">
                <span
                  dir="auto"
                  className="text-xs font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-md bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300 bidi-isolate"
                >
                  {brandDisplay}
                </span>
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  {t('availableAcross')} <strong className="text-slate-800 dark:text-slate-200">{uniqueStoresCount}</strong>{' '}
                  {uniqueStoresCount === 1 ? t('storeSingular') : t('storePlural')} ({productOffers.length}{' '}
                  {t('offersCount')})
                </span>
              </div>

              <h1
                dir="auto"
                className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white leading-tight bidi-isolate text-start"
              >
                {brandDisplay} {modelDisplay}
              </h1>

              {bestOffer?.name && (
                <p
                  dir="auto"
                  className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1.5 line-clamp-2 bidi-isolate text-start"
                >
                  {bestOffer.name}
                </p>
              )}
            </div>

            {/* Best Price Callout Box */}
            <div className="p-4 sm:p-5 rounded-xl bg-slate-50 dark:bg-obsidian-900 border border-slate-200/90 dark:border-obsidian-700 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                    {t('bestAvailablePrice')}
                  </span>
                  {bestOffer && <StoreBadge store={bestOffer.store} size="xs" />}
                  {bestOffer?.scrape_date && <time className="text-xs font-semibold">{lang==='ar'?'آخر مراجعة':'Last checked'} {bestOffer.scrape_date}</time>}
                </div>

                {bestOffer?.effective_price !== null && bestOffer?.effective_price !== undefined ? (
                  <div className="flex flex-wrap items-baseline gap-2.5">
                    <span className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
                      {formatPrice(bestOffer.effective_price, lang)}
                    </span>
                    {bestOffer.original_price &&
                      bestOffer.original_price > bestOffer.effective_price && (
                        <span className="text-sm line-through text-slate-400 font-mono tabular-price">
                          {formatPrice(bestOffer.original_price, lang)}
                        </span>
                      )}
                    {bestOffer.discount_percent >= 1 && (
                      <span className="px-2 py-0.5 rounded-md text-xs font-bold bg-deal-600 text-white tabular-price">
                        -{Math.round(bestOffer.discount_percent)}%
                      </span>
                    )}
                  </div>
                ) : (
                  <div className="text-lg font-bold text-slate-500 dark:text-slate-400">
                    {t('priceUnavailable')}
                  </div>
                )}
              </div>

              {bestOffer?.link && (
                <a
                  href={bestOffer.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="dh-btn-primary shrink-0 px-5 py-3"
                >
                  <span>{t('goToStore')}</span>
                  <ArrowUpRight className="w-4 h-4" />
                </a>
              )}
            </div>

            {/* Variant / Configuration Selector (if multiple match_ids exist) */}
            {variantGroups.length > 1 && (
              <div className="space-y-2">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                  {t('configurationsTitle')} ({variantGroups.length})
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => {setSelectedMatchId('all');setTrace('')}}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                      selectedMatchId === 'all'
                        ? 'bg-slate-900 text-white border-slate-900 dark:bg-brand-500 dark:text-obsidian-950 dark:border-brand-500'
                        : 'bg-white dark:bg-obsidian-800 border-slate-200 dark:border-obsidian-700 text-slate-700 dark:text-slate-200 hover:border-brand-400'
                    }`}
                  >
                    {t('allConfigurations')} ({productOffers.length})
                  </button>

                  {variantGroups.map((vg) => {
                    const active = selectedMatchId === vg.matchId;
                    return (
                      <button
                        key={vg.matchId}
                        type="button"
                        onClick={() => {setSelectedMatchId(vg.matchId);setTrace("")}}
                        className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                          active
                            ? 'bg-slate-900 text-white border-slate-900 dark:bg-brand-500 dark:text-obsidian-950 dark:border-brand-500'
                            : 'bg-white dark:bg-obsidian-800 border-slate-200 dark:border-obsidian-700 text-slate-700 dark:text-slate-200 hover:border-brand-400'
                        }`}
                      >
                        <span dir="ltr" className="bidi-isolate">
                          {vg.label}
                        </span>
                        {vg.lowestPrice !== null && (
                          <span className="opacity-80 font-mono tabular-price">
                            • {formatPrice(vg.lowestPrice, lang)}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Verified Cross-Store Match Callout (from matches/{slug}.json if present) */}
            {productMatches.length > 0 && (
              <div className="p-3.5 rounded-xl bg-emerald-50/70 dark:bg-emerald-500/10 border border-emerald-200/80 dark:border-emerald-500/25 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2 text-emerald-900 dark:text-emerald-300 font-semibold">
                  <Layers className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>
                    {t('crossStoreExactMatches')}: {productMatches.length}
                  </span>
                </div>
                {productMatches[0].price_spread > 0 && (
                  <span className="font-mono font-bold text-emerald-700 dark:text-emerald-400 tabular-price">
                    {t('priceSpreadLabel')}: {formatPrice(productMatches[0].price_spread, lang)} (
                    {Math.round(productMatches[0].price_spread_pct)}%)
                  </span>
                )}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Cross-Store Comparison Table */}
      <section className="dh-card overflow-hidden">
        <div className="p-5 border-b border-slate-200/80 dark:border-obsidian-800 flex items-center justify-between">
          <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-white">
            {t('comparisonTableTitle')} ({tableOffers.length})
          </h2>
          <label className="inline-flex items-center text-xs font-bold gap-2 cursor-pointer">
            <input type="checkbox" checked={todayOnly} onChange={e=>setTodayOnly(e.target.checked)}/>
            {lang==='ar'?'أسعار اتراجعت النهارده (UTC)':'Checked today (UTC)'}
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-obsidian-900/80 text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-slate-200/80 dark:border-obsidian-800">
                <th className="py-3.5 px-4 text-start">{t('colStore')}</th>
                <th className="py-3.5 px-4 text-start">{t('colVariantSeller')}</th>
                <th className="py-3.5 px-4 text-start">{t('colStock')}</th>
                <th className="py-3.5 px-4 text-start">{t('colRating')}</th>
                <th className="py-3.5 px-4 text-end">{t('colPrice')}</th>
                <th className="py-3.5 px-4 text-end">{t('colAction')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
              {!tableOffers.length && <tr><td colSpan={6} className="text-center py-10">{lang==='ar'?'مفيش سعر مؤكد للاختيار ده النهارده':'No prices confirmed today for this selection.'}</td></tr>}
              {tableOffers.map((off, idx) => {
                const isLowest =
                  idx === 0 &&
                  off.is_in_stock &&
                  off.effective_price !== null &&
                  tableOffers.length > 1;
                const savingsVsHighest =
                  off.effective_price !== null &&
                  highestPricedOfferValue > off.effective_price
                    ? highestPricedOfferValue - off.effective_price
                    : 0;

                return (
                  <tr
                    key={off.full_id}
                    className={`transition-colors ${
                      isLowest
                        ? 'bg-emerald-50/40 dark:bg-emerald-500/5 hover:bg-emerald-50/70 dark:hover:bg-emerald-500/10'
                        : 'hover:bg-slate-50/80 dark:hover:bg-obsidian-800/50'
                    }`}
                  >
                    {/* Store */}
                    <td className="py-4 px-4 align-middle whitespace-nowrap">
                      <div className="flex flex-col items-start gap-1">
                        <StoreBadge store={off.store} size="md" />
                        {isLowest && (
                          <span className="inline-flex items-center gap-1 text-[10px] font-bold text-deal-700 dark:text-deal-400">
                            <Award className="w-3 h-3" />
                            {t('lowestPriceBadge')}
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Offer Title & Seller */}
                    <td className="py-4 px-4 align-middle max-w-md">
                      <p
                        dir="auto"
                        className="font-semibold text-slate-900 dark:text-slate-100 line-clamp-2 text-xs sm:text-sm bidi-isolate"
                      >
                        {off.name}
                      </p>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                        <span>{off.seller || t('defaultSeller')}</span>
                        {priceHistory[off.full_id]?.length > 0 && <button type="button" style={{color:'var(--accent)'}} className="inline-flex items-center gap-1 font-bold" onClick={()=>{
                          setTrace(off.full_id);
                          setWindowDays(90);
                          document.getElementById('history')?.scrollIntoView({block:'center'});
                        }}><TrendingUp size={14}/>{lang==='ar'?'سجل السعر':'Price history'}</button>}
                        {off.scrape_date && <time dateTime={off.scrape_date}>{lang === 'ar' ? 'آخر مراجعة' : 'Last checked'} {off.scrape_date}</time>}
                        <span className="text-slate-300 dark:text-obsidian-700">•</span>
                        <span dir="ltr" className="font-medium text-slate-600 dark:text-slate-300 bidi-isolate">
                          {buildVariantLabel(off.specs, lang)}
                        </span>
                      </div>
                    </td>

                    {/* Stock Status */}
                    <td className="py-4 px-4 align-middle whitespace-nowrap">
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          off.is_in_stock
                            ? 'bg-deal-50 text-deal-700 dark:bg-deal-500/15 dark:text-deal-400'
                            : 'bg-slate-100 text-slate-500 dark:bg-obsidian-800 dark:text-slate-400'
                        }`}
                      >
                        {off.is_in_stock ? t('inStock') : t('outOfStock')}
                      </span>
                      {off.availability && off.availability !== 'In Stock' && off.availability !== 'Out of Stock' && (
                        <div className="text-[11px] text-slate-400 dark:text-slate-500 mt-1 max-w-[160px] truncate">
                          {off.availability}
                        </div>
                      )}
                    </td>

                    {/* Rating & Verified */}
                    <td className="py-4 px-4 align-middle whitespace-nowrap">
                      <div className="flex flex-col items-start gap-1">
                        {off.rate_numeric !== null && off.rate_numeric > 0 ? (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-700 dark:text-slate-200 tabular-price">
                            <Star className="w-3.5 h-3.5 fill-brand-400 text-brand-400" />
                            {off.rate_numeric.toFixed(1)}
                            {off.number_of_rates ? (
                              <span className="text-slate-400 font-normal">
                                ({off.number_of_rates})
                              </span>
                            ) : null}
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">—</span>
                        )}

                        {off.is_verified_badge && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-sky-600 dark:text-sky-400">
                            <CheckCircle2 className="w-3 h-3" />
                            {t('verifiedBadge')}
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Price & Savings vs Highest */}
                    <td className="py-4 px-4 align-middle text-end whitespace-nowrap">
                      {off.effective_price !== null ? (
                        <div>
                          <div className="text-base font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
                            {formatPrice(off.effective_price, lang)}
                          </div>
                          {off.original_price && off.original_price > off.effective_price && (
                            <div className="text-xs line-through text-slate-400 font-mono tabular-price">
                              {formatPrice(off.original_price, lang)}
                            </div>
                          )}
                          {savingsVsHighest > 1 && (
                            <div className="text-[11px] font-semibold text-deal-600 dark:text-deal-400 tabular-price mt-0.5">
                              -{formatPrice(savingsVsHighest, lang)} {t('vsHighest')}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span className="text-xs font-medium text-slate-400">
                          {t('priceUnavailable')}
                        </span>
                      )}
                    </td>

                    {/* External Store CTA */}
                    <td className="py-4 px-4 align-middle text-end whitespace-nowrap">
                      <a
                        href={off.link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={
                          isLowest ? 'dh-btn-primary text-xs py-2 px-3.5' : 'dh-btn-secondary text-xs py-2 px-3.5'
                        }
                      >
                        <span>{t('goToStore')}</span>
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </a>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Bottom Split: Specifications Grid + Price History Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Specifications Grid */}
        <section className="lg:col-span-5 dh-card p-5 sm:p-6">
          <div className="flex items-center gap-2 mb-4">
            <ShieldCheck className="w-5 h-5 text-brand-500" />
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {t('specificationsTitle')}
            </h2>
          </div>

          {mergedSpecs.length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {t('noSpecsAvailable')}
            </p>
          ) : (
            <dl className="divide-y divide-slate-100 dark:divide-obsidian-800">
              {mergedSpecs.map(([k, v]) => (
                <div key={k} className="py-2.5 flex items-center justify-between gap-4 text-sm">
                  <dt className="text-slate-500 dark:text-slate-400 font-medium">
                    {getFacetLabel(k, lang)}
                  </dt>
                  <dd
                    dir="ltr"
                    className="font-semibold text-slate-900 dark:text-slate-100 text-end bidi-isolate"
                  >
                    {formatSpecValue(k, v, lang)}
                  </dd>
                </div>
              ))}
            </dl>
          )}
        </section>

        {/* Price History Chart (Recharts) */}
        <section id="history" className="lg:col-span-7 min-w-0 dh-card p-5 sm:p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-emerald-500" />
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                {t('priceHistoryTitle')}
              </h2>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mb-4">
            <select aria-label={lang==='ar'?'اختيار العرض':'Choose an offer'} value={activeTrace?.offer.full_id || ''} className="dh-input min-w-0 flex-1 basis-48" onChange={e=>setTrace(e.target.value)}>
              <option value="">{lang==='ar'?'عرض واحد لكل متجر':'One offer per store'}</option>
              {series.map(({offer,points})=><option key={offer.full_id} value={offer.full_id}>
                {getStoreLabel(offer.store,lang)} · {buildVariantLabel(offer.specs,lang)} · {offer.full_id.split('__').pop()} ({points.length})
              </option>)}
            </select>
            <div className="flex gap-1">{[7,30,90].map(days=><button className={days===windowDays?'dh-btn-primary':'dh-btn-secondary'} key={days} onClick={()=>setWindowDays(days)} aria-pressed={windowDays===days}>{days}{lang==='ar'?' ي':'d'}</button>)}</div>
          </div>
          <div className="space-y-2 mb-4">{chartModel.group.map(({offer,points})=>{
            const last=points[points.length-1];
            const delta=last.value-points[0].value;
            return <button key={offer.full_id} onClick={()=>setTrace(activeTrace?'':offer.full_id)} className="flex w-full justify-between gap-2 items-center text-start text-xs p-3 rounded-xl bg-slate-50 dark:bg-obsidian-800">
              <span><b>{getStoreLabel(offer.store,lang)} · {points.length} {lang==='ar'?'قراءة':points.length===1?'check':'checks'}</b><br/>{labelDate(last.time,last.exact)}{last.exact?' UTC':''}</span>
              <span className="text-end"><b>{formatPrice(last.value,lang)}</b><br/>{points.length>1 && <span className={delta<0?'text-emerald-600 dark:text-emerald-400':delta>0?'text-red-500':''} dir="ltr">{delta>0?'+':''}{formatPrice(delta,lang)}</span>}</span>
            </button>;
          })}</div>
          {chartModel.seriesOffers.length === 0 ? (
            <div className="p-8 rounded-xl bg-slate-50 dark:bg-obsidian-900 text-center text-sm text-slate-500 dark:text-slate-400">
              {t('priceHistoryNoData')}
            </div>
          ) : (
            <>
              {chartModel.isSinglePointBaseline && (
                <div className="mb-4 p-3 rounded-lg bg-brand-50/80 dark:bg-brand-500/10 border border-brand-200/80 dark:border-brand-500/25 flex items-start gap-2.5 text-xs text-slate-700 dark:text-slate-300">
                  <Info className="w-4 h-4 text-brand-600 dark:text-brand-400 shrink-0 mt-0.5" />
                  <span>{t('priceHistorySinglePointNote')}</span>
                </div>
              )}

              <div className="h-72 w-full" dir="ltr">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={chartModel.rows}
                    margin={{ top: 12, right: 20, left: 12, bottom: 8 }}
                  >
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke={theme === 'dark' ? '#242C40' : '#E2E8F0'}
                    />
                    <XAxis
                      dataKey="time" type="number" scale="time" domain={['dataMin','dataMax']}
                      minTickGap={30} tickFormatter={(v:number)=>labelDate(v,chartModel.rows.length>1 && chartModel.rows.at(-1)!.time-chartModel.rows[0].time<86400000)}
                      tick={{
                        fill: theme === 'dark' ? '#94A3B8' : '#64748B',
                        fontSize: 12,
                      }}
                    />
                    <YAxis
                      domain={['auto', 'auto']}
                      tickFormatter={(val: number) =>
                        val.toLocaleString("en-US")
                      }
                      tick={{
                        fill: theme === 'dark' ? '#94A3B8' : '#64748B',
                        fontSize: 12,
                      }}
                    />
                    <Tooltip labelFormatter={(v)=>labelDate(Number(v),chartModel.hasTime.has(Number(v)))+(chartModel.hasTime.has(Number(v))?' UTC':'')}
                      contentStyle={{
                        backgroundColor: theme === 'dark' ? '#131722' : '#FFFFFF',
                        borderColor: theme === 'dark' ? '#242C40' : '#E2E8F0',
                        borderRadius: '0.75rem',
                        fontSize: '12px',
                      }}
                      formatter={(val: unknown, name: unknown) => [
                        formatPrice(Number(val), lang),
                        String(name || ''),
                      ]}
                    />
                    <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
                    {chartModel.seriesOffers.map((off, idx) => {
                      const baseColor =
                        STORE_LINE_COLORS[off.store.toLowerCase()] ||
                        ['#F59E0B', '#10B981', '#0EA5E9', '#F43F5E'][idx % 4];
                      const legendLabel = `${getStoreLabel(off.store, lang)} (${buildVariantLabel(off.specs, lang)})`;

                      return (
                        <Line
                          key={off.full_id}
                          type="linear"
                          dataKey={'price'+idx}
                          name={legendLabel}
                          stroke={baseColor}
                          strokeWidth={2.5}
                          connectNulls
                          dot={{ r: chartModel.rows.length>35 ? 2 : 4, strokeWidth: 2, fill: baseColor }}
                          activeDot={{ r: 8 }}
                        />
                      );
                    })}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
};
