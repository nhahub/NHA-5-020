import React from 'react';
import { Link } from 'react-router-dom';
import { Tag } from 'lucide-react';
import { useCatalogMeta } from '../../context/CatalogMetaContext';
import { usePreferences } from '../../context/PreferencesContext';
import { formatDateTime, getCategoryLabel } from '../../utils/formatters';
import { StoreBadge } from '../common/StoreBadge';

export const Footer: React.FC = () => {
  const { lang, t } = usePreferences();
  const { meta, orderedCategories } = useCatalogMeta();

  return (
    <footer className="mt-16 border-t border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
      <div className="dh-container py-10">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8">
          {/* Brand Column */}
          <div className="md:col-span-5 space-y-3">
            <Link to="/" className="inline-flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-slate-900 dark:bg-brand-500 flex items-center justify-center">
                <Tag className="w-4 h-4 text-brand-400 dark:text-obsidian-950" />
              </div>
              <span className="text-lg font-extrabold text-slate-900 dark:text-white">
                {t('brandName')}
              </span>
            </Link>
            <p className="text-sm text-slate-600 dark:text-slate-400 max-w-md leading-relaxed">
              {lang==='ar' ? 'قارن الأسعار بين المتاجر الأربعة. تاريخ آخر مراجعة ظاهر جنب كل عرض.' : 'Compare prices across four stores. Each offer shows when its price was last checked.'}
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <StoreBadge store="amazon" size="xs" />
              <StoreBadge store="noon" size="xs" />
              <StoreBadge store="dream2000" size="xs" />
              <StoreBadge store="dubaiphone" size="xs" />
            </div>
          </div>

          {/* Categories Column */}
          <div className="md:col-span-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-200 mb-3">
              {t('allCategories')}
            </h3>
            <ul className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              {orderedCategories.map((cat) => (
                <li key={cat.slug}>
                  <Link
                    to={`/category/${cat.slug}`}
                    className="text-slate-600 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                  >
                    {getCategoryLabel(cat.slug, lang, cat.label)}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Platform Links Column */}
          <div className="md:col-span-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-200 mb-3">
              {t('brandName')}
            </h3>
            <ul className="space-y-2 text-sm">
              <li>
                <Link
                  to="/deals"
                  className="text-slate-600 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                >
                  {t('hotDeals')}
                </Link>
              </li>
              <li>
                <Link
                  to="/analytics"
                  className="text-slate-600 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                >
                  {t('analytics')}
                </Link>
              </li>
              <li>
                <Link
                  to="/about"
                  className="text-slate-600 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                >
                  {t('aboutUs')}
                </Link>
              </li>
              {meta?.generated_at_utc && (
                <li className="pt-2 text-xs text-slate-500 dark:text-slate-500">
                  {t('statUpdated')}: {formatDateTime(meta.generated_at_utc, lang)}
                </li>
              )}
            </ul>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t border-slate-100 dark:border-obsidian-800 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-400">
          <p>{t('footerBuiltWith')}</p>
          <p>{t('footerDisclaimer')}</p>
        </div>
      </div>
    </footer>
  );
};
