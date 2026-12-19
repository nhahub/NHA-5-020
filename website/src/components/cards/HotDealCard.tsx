import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Award, CheckCircle2, Flame, TrendingDown } from 'lucide-react';
import type { HotDealItem } from '../../types/data';
import { usePreferences } from '../../context/PreferencesContext';
import { formatPrice, formatSpecValue } from '../../utils/formatters';
import { ProductImage } from '../common/ProductImage';
import { StoreBadge } from '../common/StoreBadge';

interface HotDealCardProps {
  deal: HotDealItem;
}

export const HotDealCard: React.FC<HotDealCardProps> = ({ deal }) => {
  const { lang, t } = usePreferences();

  const specPreviewEntries = Object.entries(deal.specs || {})
    .filter(([k, v]) => ['ram', 'storage', 'cpu', 'screen_size', 'resolution'].includes(k) && v && v !== 'not_applicable')
    .slice(0, 3);

  return (
    <article className="dh-card-interactive flex flex-col p-4 relative overflow-hidden">
      {/* Top Badge Strip */}
      <div className="flex items-center justify-between gap-2 mb-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {deal.discount_percent >= 1 && (
            <span className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-bold bg-deal-600 text-white tabular-price">
              -{Math.round(deal.discount_percent)}%
            </span>
          )}
          {deal.below_market_pct !== null && deal.below_market_pct >= 1 && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30 tabular-price">
              <TrendingDown className="w-3 h-3" />
              {Math.round(deal.below_market_pct)}% {t('belowMarket')}
            </span>
          )}
          {deal.is_all_time_low && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-brand-100 text-brand-700 dark:bg-brand-500/20 dark:text-brand-300">
              <Award className="w-3 h-3" />
              {t('allTimeLow')}
            </span>
          )}
        </div>

        <span
          title={`${t('dealScoreLabel')}: ${deal.deal_score.toFixed(1)}`}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-slate-100 dark:bg-obsidian-800 text-slate-700 dark:text-brand-400 shrink-0 tabular-price"
        >
          <Flame className="w-3 h-3 text-brand-500" />
          {Math.round(deal.deal_score)}
        </span>
      </div>

      {/* Image */}
      <Link
        to={`/product/${deal.category_slug}/${encodeURIComponent(deal.id_part_1)}`}
        className="block mb-3 group"
      >
        <ProductImage
          src={deal.image_link}
          alt={deal.name}
          categorySlug={deal.category_slug}
          className="h-40 w-full border border-slate-100 dark:border-obsidian-700/60"
          imgClassName="group-hover:scale-105"
        />
      </Link>

      {/* Brand + Store */}
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span
          dir="auto"
          className="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-400 truncate bidi-isolate"
        >
          {formatSpecValue('brand', deal.brand_std, lang)}
        </span>
        <div className="flex items-center gap-1">
          {deal.is_verified_badge && (
            <span className="inline-flex items-center gap-0.5 text-[11px] font-medium text-sky-600 dark:text-sky-400">
              <CheckCircle2 className="w-3.5 h-3.5" />
            </span>
          )}
          <StoreBadge store={deal.store} size="xs" />
        </div>
      </div>

      {/* Product Title */}
      <Link
        to={`/product/${deal.category_slug}/${encodeURIComponent(deal.id_part_1)}`}
        className="hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
      >
        <h3
          dir="auto"
          className="text-sm font-semibold text-slate-900 dark:text-slate-100 line-clamp-2 min-h-[2.5rem] leading-snug bidi-isolate text-start"
        >
          {deal.name || `${deal.brand_std} ${deal.model_name_std}`}
        </h3>
      </Link>

      {/* Quick Specs */}
      {specPreviewEntries.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {specPreviewEntries.map(([k, v]) => (
            <span
              key={k}
              dir="ltr"
              className="px-1.5 py-0.5 text-[11px] font-medium rounded bg-slate-100 dark:bg-obsidian-800 text-slate-600 dark:text-slate-300 bidi-isolate"
            >
              {formatSpecValue(k, v, lang)}
            </span>
          ))}
        </div>
      )}

      {/* Pricing */}
      <div className="mt-auto pt-3 border-t border-slate-100 dark:border-obsidian-800">
        <div className="flex items-baseline justify-between gap-2 mb-3">
          <div>
            <div className="text-lg font-extrabold text-slate-900 dark:text-white font-mono tabular-price">
              {formatPrice(deal.effective_price, lang)}
            </div>
            {deal.original_price && deal.original_price > deal.effective_price && (
              <div className="flex items-center gap-2 text-xs">
                <span className="line-through text-slate-400 dark:text-slate-500 font-mono tabular-price">
                  {formatPrice(deal.original_price, lang)}
                </span>
                {deal.savings > 0 && (
                  <span className="font-semibold text-deal-600 dark:text-deal-400 tabular-price">
                    {t('saveAmount')} {formatPrice(deal.savings, lang)}
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {deal.checked && <time className="block mb-3 text-xs" style={{color:'var(--muted)'}}>{lang==='ar'?'آخر مراجعة':'Last checked'} {deal.checked}</time>}
        {/* Actions: Compare internal + Cheapest Store external CTA */}
        <div className="grid grid-cols-2 gap-2">
          <Link
            to={`/product/${deal.category_slug}/${encodeURIComponent(deal.id_part_1)}`}
            className="dh-btn-secondary text-xs py-2 px-2.5"
          >
            {t('compareOffers')} ({deal.match_store_count})
          </Link>
          <a
            href={deal.link}
            target="_blank"
            rel="noopener noreferrer"
            className="dh-btn-primary text-xs py-2 px-2.5"
          >
            <span>{t('buyAtStore')}</span>
            <ArrowUpRight className="w-3.5 h-3.5 shrink-0" />
          </a>
        </div>
      </div>
    </article>
  );
};
