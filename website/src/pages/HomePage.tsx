import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  Clock,
  Flame,
  Layers,
  Package,
  ShoppingBag,
  TrendingDown,
} from 'lucide-react';
import { useCatalogMeta } from '../context/CatalogMetaContext';
import { usePreferences } from '../context/PreferencesContext';
import { fetchHotDeals, fetchPriceDrops } from '../services/dataService';
import type { HotDealItem, PriceDropItem } from '../types/data';
import {
  formatDateTime,
  formatNumber,
  formatPrice,
  getCategoryLabel,
} from '../utils/formatters';
import { HotDealCard } from '../components/cards/HotDealCard';
import { CategoryIcon } from '../components/common/CategoryIcon';
import { ProductImage } from '../components/common/ProductImage';
import { StoreBadge } from '../components/common/StoreBadge';

export const HomePage: React.FC = () => {
  const { lang, t } = usePreferences();
  const { meta, orderedCategories } = useCatalogMeta();

  const [hotDeals, setHotDeals] = useState<HotDealItem[]>([]);
  const [priceDrops, setPriceDrops] = useState<PriceDropItem[]>([]);
  const [selectedDealCat, setSelectedDealCat] = useState<string>('all');
  const [loadingDeals, setLoadingDeals] = useState(true);

  useEffect(() => {
    document.title = `${t('brandName')} — ${t('brandTagline')}`;
  }, [lang, t]);

  useEffect(() => {
    let active = true;
    Promise.all([fetchHotDeals(), fetchPriceDrops()])
      .then(([deals, drops]) => {
        if (!active) return;
        setHotDeals(deals);
        setPriceDrops(drops);
      })
      .catch((err) => console.error('Failed loading home deals/drops:', err))
      .finally(() => {
        if (active) setLoadingDeals(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const dealCategories = useMemo(() => {
    const counts = new Map<string, number>();
    for (const d of hotDeals) {
      counts.set(d.category_slug, (counts.get(d.category_slug) || 0) + 1);
    }
    return Array.from(counts.entries()).sort((a, b) => b[1] - a[1]);
  }, [hotDeals]);

  const visibleHotDeals = useMemo(() => {
    const list =
      selectedDealCat === 'all'
        ? hotDeals
        : hotDeals.filter((d) => d.category_slug === selectedDealCat);
    return list.slice(0, 8);
  }, [hotDeals, selectedDealCat]);

  return (
    <div className="space-y-12 pb-8">
      {/* Compact Hero with Live Catalog Stats */}
      <section className="border-b border-slate-200/80 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
        <div className="dh-container py-8 sm:py-11">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-7 space-y-4">
              <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
                {t('heroTitle')}
              </h1>
              <p className="text-sm sm:text-base text-slate-600 dark:text-slate-300 leading-relaxed max-w-2xl">
                {t('heroSubtitle')}
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link to="/deals" className="dh-btn-primary">
                  <Flame className="w-4 h-4" />
                  <span>{t('exploreHotDeals')}</span>
                </Link>
                <Link to="/analytics" className="dh-btn-secondary">
                  <BarChart3 className="w-4 h-4 text-emerald-500" />
                  <span>{t('marketAnalytics')}</span>
                </Link>
              </div>
            </div>

            {/* Live Catalog Stats Grid */}
            <div className="lg:col-span-5 grid grid-cols-2 gap-3">
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-850 border border-slate-200/80 dark:border-obsidian-700/80">
                <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-1.5">
                  <span className="text-xs font-medium">{t('statProducts')}</span>
                  <Package className="w-4 h-4 text-brand-500" />
                </div>
                <div className="text-2xl font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
                  {meta ? formatNumber(meta.total_products) : '—'}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-850 border border-slate-200/80 dark:border-obsidian-700/80">
                <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-1.5">
                  <span className="text-xs font-medium">{t('statOffers')}</span>
                  <ShoppingBag className="w-4 h-4 text-emerald-500" />
                </div>
                <div className="text-2xl font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
                  {meta ? formatNumber(meta.total_offers) : '—'}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-850 border border-slate-200/80 dark:border-obsidian-700/80">
                <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-1.5">
                  <span className="text-xs font-medium">{t('statMatches')}</span>
                  <Layers className="w-4 h-4 text-sky-500" />
                </div>
                <div className="text-2xl font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
                  {meta ? formatNumber(meta.total_matches) : '—'}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-850 border border-slate-200/80 dark:border-obsidian-700/80">
                <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-1.5">
                  <span className="text-xs font-medium">{t('statUpdated')}</span>
                  <Clock className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-base sm:text-lg font-bold text-slate-900 dark:text-white truncate">
                  {meta ? formatDateTime(meta.generated_at_utc, lang) : '—'}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {meta?.sample && (
        <section className="dh-container" id="price-check">
          <h2 className="font-bold text-xl sm:text-2xl">{lang === 'ar' ? 'آخر مراجعة للأسعار' : 'Latest price check'}</h2>
          <p className="mt-1 mb-5 text-sm text-slate-600 dark:text-slate-300">
            {lang === 'ar'
              ? `راجعنا ${meta.sample.checked} عرضًا يوم ${meta.sample.date}. تغيّر سعر ${meta.sample.changed} منها مقارنة بنسخة ${meta.sample.before}. باقي الكتالوج يحتفظ بآخر أسعار مسجّلة.`
              : `${meta.sample.checked} offers checked on ${meta.sample.date} · ${meta.sample.changed} prices changed since the ${meta.sample.before} snapshot. Other offers retain their last recorded prices.`}
          </p>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {meta.sample.items.map(item => (
              <Link key={item.full_id} to={`/product/${item.category_slug}/${encodeURIComponent(item.id_part_1)}`}
                className="flex items-center gap-4 p-4 rounded-xl border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 hover:border-brand-500">
                <ProductImage src={item.image_link} alt={item.name} categorySlug={item.category_slug} className="w-20 h-24 shrink-0" />
                <div className="min-w-0 space-y-2">
                  <div className="text-xs text-slate-500 dark:text-slate-300">{item.store} · {item.is_in_stock ? (lang === 'ar' ? 'متاح' : 'In stock') : (lang === 'ar' ? 'غير متاح' : 'Out of stock')}</div>
                  <div dir="auto" className="font-semibold text-sm line-clamp-2">{item.name}</div>
                  <div className="flex gap-2 items-baseline flex-wrap">
                    <b>{formatPrice(item.effective_price, lang)}</b>
                    {item.previous != null && item.previous !== item.effective_price && <del className="text-xs text-slate-500 dark:text-slate-400">{formatPrice(item.previous, lang)}</del>}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Category Showcase Grid */}
      <section className="dh-container">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 mb-5">
          <div>
            <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-white">
              {t('browseByCategory')}
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
              {t('browseByCategorySub')}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
          {orderedCategories.map((cat) => (
            <Link
              key={cat.slug}
              to={`/category/${cat.slug}`}
              className="dh-card-interactive p-4 flex flex-col justify-between group"
            >
              <div className="flex items-start justify-between gap-2 mb-3">
                <div className="w-10 h-10 rounded-xl bg-slate-100 dark:bg-obsidian-800 group-hover:bg-brand-500/15 flex items-center justify-center text-slate-700 dark:text-brand-400 group-hover:text-brand-600 transition-colors">
                  <CategoryIcon slug={cat.slug} className="w-5 h-5" />
                </div>
                <ArrowRight className="w-4 h-4 text-slate-300 dark:text-slate-600 group-hover:text-brand-500 group-hover:translate-x-0.5 rtl:rotate-180 rtl:group-hover:-translate-x-0.5 transition-all" />
              </div>

              <div>
                <h3 className="font-bold text-sm sm:text-base text-slate-900 dark:text-white group-hover:text-brand-600 dark:group-hover:text-brand-400 transition-colors">
                  {getCategoryLabel(cat.slug, lang, cat.label)}
                </h3>
                <div className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-xs text-slate-500 dark:text-slate-400">
                  <span className="tabular-price">
                    <strong className="font-semibold text-slate-700 dark:text-slate-300">
                      {formatNumber(cat.product_count)}
                    </strong>{' '}
                    {t('productsCount')}
                  </span>
                  <span className="text-slate-300 dark:text-obsidian-700">•</span>
                  <span className="tabular-price">
                    {formatNumber(cat.offer_count)} {t('offersCount')}
                  </span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* Hot Deals Section with Category Filter Pills */}
      <section className="dh-container">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-4">
          <div>
            <div className="flex items-center gap-2">
              <Flame className="w-5 h-5 text-brand-500" />
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-white">
                {t('hotDealsTitle')}
              </h2>
            </div>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
              {t('hotDealsSubtitle')}
            </p>
          </div>

          <Link
            to="/deals"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-600 dark:text-brand-400 hover:underline shrink-0"
          >
            <span>{t('hotDeals')}</span>
            <ArrowRight className="w-4 h-4 rtl:rotate-180" />
          </Link>
        </div>

        {/* Category Filter Pills */}
        <div className="flex items-center gap-2 overflow-x-auto no-scrollbar pb-3 mb-3">
          <button
            type="button"
            onClick={() => setSelectedDealCat('all')}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-colors ${
              selectedDealCat === 'all'
                ? 'bg-slate-900 text-white dark:bg-brand-500 dark:text-obsidian-950'
                : 'bg-white dark:bg-obsidian-850 border border-slate-200 dark:border-obsidian-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-obsidian-800'
            }`}
          >
            {t('allDealsFilter')} ({hotDeals.length})
          </button>

          {dealCategories.map(([slug, count]) => (
            <button
              key={slug}
              type="button"
              onClick={() => setSelectedDealCat(slug)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-colors ${
                selectedDealCat === slug
                  ? 'bg-slate-900 text-white dark:bg-brand-500 dark:text-obsidian-950'
                  : 'bg-white dark:bg-obsidian-850 border border-slate-200 dark:border-obsidian-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-obsidian-800'
              }`}
            >
              <CategoryIcon slug={slug} className="w-3.5 h-3.5" />
              <span>{getCategoryLabel(slug, lang)}</span>
              <span className="opacity-75 tabular-price">({count})</span>
            </button>
          ))}
        </div>

        {loadingDeals ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div key={idx} className="dh-card h-80 animate-pulse p-4 bg-slate-100/60 dark:bg-obsidian-850" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {visibleHotDeals.map((deal) => (
              <HotDealCard key={deal.full_id} deal={deal} />
            ))}
          </div>
        )}
      </section>

      {/* Recent Price Drops Section (with graceful Day-1 empty state) */}
      <section className="dh-container">
        <div className="mb-4">
          <div className="flex items-center gap-2">
            <TrendingDown className="w-5 h-5 text-deal-500" />
            <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-white">
              {t('recentPriceDrops')}
            </h2>
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {t('recentPriceDropsSub')}
          </p>
        </div>

        {priceDrops.length === 0 ? (
          <div className="dh-card p-6 sm:p-8 flex flex-col sm:flex-row items-start sm:items-center gap-4 border-dashed">
            <div className="w-12 h-12 rounded-xl bg-deal-50 dark:bg-deal-500/15 text-deal-600 dark:text-deal-400 flex items-center justify-center shrink-0">
              <Activity className="w-6 h-6" />
            </div>
            <div className="space-y-1">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                {t('priceDropsEmptyTitle')}
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
                {t('priceDropsEmptyDesc')}
              </p>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {priceDrops.slice(0, 8).map((drop) => {
              const oldP = drop.previous_price ?? drop.old_price ?? drop.original_price ?? null;
              const newP = drop.current_price ?? drop.new_price ?? drop.effective_price ?? null;
              const pct = drop.drop_pct ?? drop.discount_percent ?? null;

              return (
                <article key={drop.full_id} className="dh-card-interactive p-4 flex flex-col">
                  <div className="flex items-center justify-between mb-2">
                    {pct !== null && (
                      <span className="px-2 py-0.5 rounded-md text-xs font-bold bg-deal-600 text-white tabular-price">
                        -{Math.round(pct)}%
                      </span>
                    )}
                    <StoreBadge store={drop.store} size="xs" />
                  </div>
                  <Link
                    to={`/product/${drop.category_slug}/${encodeURIComponent(drop.id_part_1)}`}
                    className="mb-3 block"
                  >
                    <ProductImage
                      src={drop.image_link}
                      alt={drop.name}
                      categorySlug={drop.category_slug}
                      className="h-36 w-full"
                    />
                  </Link>
                  <h3
                    dir="auto"
                    className="text-sm font-semibold text-slate-900 dark:text-slate-100 line-clamp-2 mb-3 bidi-isolate"
                  >
                    {drop.name}
                  </h3>
                  <div className="mt-auto pt-3 border-t border-slate-100 dark:border-obsidian-800 flex items-center justify-between gap-2">
                    <div>
                      <div className="text-base font-bold text-slate-900 dark:text-white font-mono tabular-price">
                        {formatPrice(newP, lang)}
                      </div>
                      {oldP && (
                        <div className="text-xs line-through text-slate-400 font-mono tabular-price">
                          {formatPrice(oldP, lang)}
                        </div>
                      )}
                    </div>
                    <a
                      href={drop.link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="dh-btn-primary text-xs py-1.5 px-3"
                    >
                      <span>{t('buyAtStore')}</span>
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
};
