import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  BarChart3,
  ChevronDown,
  Flame,
  Globe,
  Info,
  Menu,
  Moon,
  Sun,
  Tag,
  X,
} from 'lucide-react';
import { useCatalogMeta } from '../../context/CatalogMetaContext';
import { usePreferences } from '../../context/PreferencesContext';
import { getCategoryLabel, getSubcategoryLabel } from '../../utils/formatters';
import { CategoryIcon } from '../common/CategoryIcon';
import { GlobalSearchBar } from './GlobalSearchBar';

export const Header: React.FC = () => {
  const { theme, toggleTheme, lang, toggleLang, t } = usePreferences();
  const { orderedCategories, facets } = useCatalogMeta();
  const location = useLocation();

  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [openDesktopDropdown, setOpenDesktopDropdown] = useState<string | null>(null);
  const [expandedMobileCats, setExpandedMobileCats] = useState<Record<string, boolean>>({});

  // Close menus on route change
  useEffect(() => {
    setMobileDrawerOpen(false);
    setOpenDesktopDropdown(null);
  }, [location.pathname, location.search]);

  const toggleMobileAccordion = (slug: string) => {
    setExpandedMobileCats((prev) => ({ ...prev, [slug]: !prev[slug] }));
  };

  return (
    <>
      <header className="sticky top-0 z-40 w-full bg-white/95 dark:bg-obsidian-900/95 backdrop-blur-md border-b border-slate-200/90 dark:border-obsidian-700/90">
        {/* Top Row: Brand, Global Search, Navigation & Controls */}
        <div className="dh-container">
          <div className="flex items-center justify-between gap-3 h-16 md:h-20">
            {/* Start: Mobile Menu + Brand Logo */}
            <div className="flex items-center gap-2.5 shrink-0">
              <button
                id="mobile-menu-toggle"
                type="button"
                onClick={() => setMobileDrawerOpen(true)}
                aria-label="Open menu"
                className="lg:hidden p-2 -ms-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                <Menu className="w-5 h-5" />
              </button>

              <Link
                to="/"
                className="flex items-center gap-2.5 group focus:outline-none"
              >
                <div className="brandmark"><Tag size={21} strokeWidth={2.6}/></div>
                <div className="wordmark" dir="ltr">Deal<span>Hunter</span></div>
              </Link>
            </div>

            {/* Center: Global Search Bar (Desktop & Tablet) */}
            <div className="hidden md:flex min-w-0 flex-1 justify-center px-2 lg:px-6">
              <GlobalSearchBar />
            </div>

            {/* End: Nav Links + Language + Dark/Light */}
            <div className="flex items-center gap-1 sm:gap-1.5 shrink-0">
              <nav className="hidden lg:flex items-center gap-1 me-2" aria-label="Primary">
                <NavLink
                  to="/deals"
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-semibold transition-colors ${
                      isActive
                        ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300'
                        : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-obsidian-800'
                    }`
                  }
                >
                  <Flame className="w-4 h-4 text-brand-500" />
                  <span>{t('hotDeals')}</span>
                </NavLink>

                <NavLink
                  to="/analytics"
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-semibold transition-colors ${
                      isActive
                        ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300'
                        : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-obsidian-800'
                    }`
                  }
                >
                  <BarChart3 className="w-4 h-4 text-emerald-500" />
                  <span>{t('analytics')}</span>
                </NavLink>

                <NavLink
                  to="/about"
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-semibold transition-colors ${
                      isActive
                        ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300'
                        : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-obsidian-800'
                    }`
                  }
                >
                  <Info className="w-4 h-4 text-sky-500" />
                  <span>{t('aboutUs')}</span>
                </NavLink>
              </nav>

              {/* Language Toggle (AR / EN) */}
              <button
                id="language-toggle-btn"
                type="button"
                onClick={toggleLang}
                aria-label={lang === 'en' ? 'Switch language to Arabic' : 'Switch language to English'}
                className="inline-flex items-center gap-1.5 h-9 px-2.5 sm:px-3 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-800 hover:bg-slate-100 dark:hover:bg-obsidian-700 text-xs font-bold text-slate-700 dark:text-slate-200 transition-colors"
              >
                <Globe className="w-3.5 h-3.5 text-brand-600 dark:text-brand-400" />
                <span>{t('switchLangLabel')}</span>
              </button>

              {/* Dark / Light Mode Toggle */}
              <button
                id="theme-toggle-btn"
                type="button"
                onClick={toggleTheme}
                aria-label={theme === 'dark' ? t('lightMode') : t('darkMode')}
                title={theme === 'dark' ? t('lightMode') : t('darkMode')}
                className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-800 hover:bg-slate-100 dark:hover:bg-obsidian-700 text-slate-700 dark:text-brand-400 transition-colors"
              >
                {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Mobile Search Bar Row */}
          <div className="md:hidden pb-3">
            <GlobalSearchBar
              inputId="global-search-input-mobile"
              dropdownId="global-search-dropdown-mobile"
            />
          </div>
        </div>

        {/* Desktop Category Menu Bar */}
        <div className={location.pathname === "/" ? "hidden" : "hidden lg:block border-t border-slate-100 dark:border-obsidian-800"}>
          <div className="dh-container">
            <ul className="flex items-center gap-1 py-1.5 text-sm" role="menubar">
              {orderedCategories.map((cat) => {
                const subcats = facets[cat.slug]?.subcategory;
                const hasSubcategories = Array.isArray(subcats) && subcats.length > 0;
                const isCategoryActive = location.pathname === `/category/${cat.slug}`;
                const isDropdownOpen = openDesktopDropdown === cat.slug;

                if (!hasSubcategories) {
                  return (
                    <li key={cat.slug} role="none">
                      <Link
                        role="menuitem"
                        to={`/category/${cat.slug}`}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors whitespace-nowrap ${
                          isCategoryActive
                            ? 'bg-slate-900 text-white dark:bg-brand-500 dark:text-obsidian-950'
                            : 'text-slate-700 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-obsidian-800 hover:text-slate-950 dark:hover:text-white'
                        }`}
                      >
                        <CategoryIcon slug={cat.slug} className="w-3.5 h-3.5 opacity-80" />
                        <span>{getCategoryLabel(cat.slug, lang, cat.label)}</span>
                      </Link>
                    </li>
                  );
                }

                // Category WITH dynamic subcategories (e.g., desktops, wearables)
                return (
                  <li
                    key={cat.slug}
                    role="none"
                    className="relative"
                    onMouseEnter={() => setOpenDesktopDropdown(cat.slug)}
                    onMouseLeave={() => setOpenDesktopDropdown(null)}
                  >
                    <div
                      className={`inline-flex items-center rounded-lg text-xs font-semibold transition-colors whitespace-nowrap ${
                        isCategoryActive
                          ? 'bg-slate-900 text-white dark:bg-brand-500 dark:text-obsidian-950'
                          : 'text-slate-700 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-obsidian-800 hover:text-slate-950 dark:hover:text-white'
                      }`}
                    >
                      <Link
                        role="menuitem"
                        to={`/category/${cat.slug}`}
                        className="inline-flex items-center gap-1.5 ps-3 pe-1.5 py-1.5"
                      >
                        <CategoryIcon slug={cat.slug} className="w-3.5 h-3.5 opacity-80" />
                        <span>{getCategoryLabel(cat.slug, lang, cat.label)}</span>
                      </Link>
                      <button
                        type="button"
                        aria-expanded={isDropdownOpen}
                        aria-label={`${getCategoryLabel(cat.slug, lang, cat.label)} subcategories`}
                        onClick={() =>
                          setOpenDesktopDropdown((prev) => (prev === cat.slug ? null : cat.slug))
                        }
                        className="pe-2.5 ps-0.5 py-1.5"
                      >
                        <ChevronDown
                          className={`w-3.5 h-3.5 transition-transform duration-150 ${
                            isDropdownOpen ? 'rotate-180' : ''
                          }`}
                        />
                      </button>
                    </div>

                    {isDropdownOpen && (
                      <div className="absolute start-0 top-full pt-1.5 w-60 z-50">
                        <div className="rounded-xl bg-white dark:bg-obsidian-850 border border-slate-200 dark:border-obsidian-700 shadow-xl p-1.5">
                          <Link
                            to={`/category/${cat.slug}`}
                            className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-bold text-brand-700 dark:text-brand-400 hover:bg-slate-50 dark:hover:bg-obsidian-800"
                          >
                            <span>
                              {t('viewAllInCategory')} {getCategoryLabel(cat.slug, lang, cat.label)}
                            </span>
                            <span className="text-[11px] font-mono tabular-price opacity-80">
                              {cat.product_count}
                            </span>
                          </Link>
                          <div className="my-1 border-t border-slate-100 dark:border-obsidian-800" />
                          {subcats.map((sub) => (
                            <Link
                              key={sub.value}
                              to={`/category/${cat.slug}?subcategory=${encodeURIComponent(sub.value)}`}
                              className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-obsidian-800 transition-colors"
                            >
                              <span>{getSubcategoryLabel(sub.value, lang)}</span>
                              <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-obsidian-700 text-[11px] font-mono tabular-price text-slate-600 dark:text-slate-300">
                                {sub.products}
                              </span>
                            </Link>
                          ))}
                        </div>
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </header>

      {/* Mobile Navigation & Category Drawer */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <aside className="relative z-10 w-80 max-w-[85vw] bg-white dark:bg-obsidian-900 h-full overflow-y-auto shadow-2xl flex flex-col border-e border-slate-200 dark:border-obsidian-700">
            <div className="flex items-center justify-between p-4 border-b border-slate-200 dark:border-obsidian-800">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-slate-900 dark:bg-brand-500 flex items-center justify-center">
                  <Tag className="w-4 h-4 text-brand-400 dark:text-obsidian-950" />
                </div>
                <span className="font-extrabold text-base text-slate-900 dark:text-white">
                  {t('brandName')}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setMobileDrawerOpen(false)}
                aria-label="Close menu"
                className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Primary Mobile Pages */}
            <div className="p-3 border-b border-slate-100 dark:border-obsidian-800 space-y-1">
              <NavLink
                to="/deals"
                className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-semibold text-slate-800 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                <Flame className="w-4 h-4 text-brand-500" />
                <span>{t('hotDeals')}</span>
              </NavLink>
              <NavLink
                to="/analytics"
                className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-semibold text-slate-800 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                <BarChart3 className="w-4 h-4 text-emerald-500" />
                <span>{t('analytics')}</span>
              </NavLink>
              <NavLink
                to="/about"
                className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-semibold text-slate-800 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                <Info className="w-4 h-4 text-sky-500" />
                <span>{t('aboutUs')}</span>
              </NavLink>
            </div>

            {/* Categories + Dynamic Subcategory Accordions */}
            <div className="p-3 flex-1">
              <div className="px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {t('allCategories')}
              </div>
              <ul className="space-y-1 mt-1">
                {orderedCategories.map((cat) => {
                  const subcats = facets[cat.slug]?.subcategory;
                  const hasSubcategories = Array.isArray(subcats) && subcats.length > 0;
                  const isExpanded = !!expandedMobileCats[cat.slug];

                  return (
                    <li key={cat.slug}>
                      <div className="flex items-center justify-between rounded-lg hover:bg-slate-100 dark:hover:bg-obsidian-800">
                        <Link
                          to={`/category/${cat.slug}`}
                          className="flex-1 flex items-center gap-2.5 px-3 py-2.5 text-sm font-semibold text-slate-800 dark:text-slate-200"
                        >
                          <CategoryIcon slug={cat.slug} className="w-4 h-4 text-brand-600 dark:text-brand-400" />
                          <span>{getCategoryLabel(cat.slug, lang, cat.label)}</span>
                          <span className="ms-auto text-xs font-mono text-slate-400 tabular-price">
                            {cat.product_count}
                          </span>
                        </Link>
                        {hasSubcategories && (
                          <button
                            type="button"
                            onClick={() => toggleMobileAccordion(cat.slug)}
                            aria-expanded={isExpanded}
                            aria-label="Toggle subcategories"
                            className="p-2.5 text-slate-500 hover:text-slate-900 dark:hover:text-white"
                          >
                            <ChevronDown
                              className={`w-4 h-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
                            />
                          </button>
                        )}
                      </div>

                      {hasSubcategories && isExpanded && (
                        <ul className="mt-1 ms-7 ps-3 border-s-2 border-slate-200 dark:border-obsidian-700 space-y-1">
                          {subcats.map((sub) => (
                            <li key={sub.value}>
                              <Link
                                to={`/category/${cat.slug}?subcategory=${encodeURIComponent(sub.value)}`}
                                className="flex items-center justify-between px-2.5 py-2 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-obsidian-800"
                              >
                                <span>{getSubcategoryLabel(sub.value, lang)}</span>
                                <span className="font-mono text-[11px] text-slate-400 tabular-price">
                                  {sub.products}
                                </span>
                              </Link>
                            </li>
                          ))}
                        </ul>
                      )}
                    </li>
                  );
                })}
              </ul>
            </div>
          </aside>
        </div>
      )}
    </>
  );
};
