import {
  CATEGORY_LABELS,
  FACET_LABELS,
  STORE_LABELS,
  SUBCATEGORY_LABELS,
  type Language,
} from '../i18n/translations';

/**
 * Formats an EGP price cleanly in English (`54,500 EGP`) or Arabic (`54,500 ج.م`).
 */
export function formatPrice(price: number | null | undefined, lang: Language): string {
  if (price === null || price === undefined || Number.isNaN(price)) {
    return lang === 'ar' ? 'غير متوفر' : 'N/A';
  }
  const hasDecimals = price % 1 !== 0;
  const formatted = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: hasDecimals ? 2 : 0,
  }).format(price);

  return lang === 'ar' ? `${formatted} ج.م` : `${formatted} EGP`;
}

export function formatNumber(num: number | null | undefined): string {
  if (num === null || num === undefined || Number.isNaN(num)) return '0';
  return new Intl.NumberFormat('en-US').format(num);
}

export function formatPercent(pct: number | null | undefined, decimals = 0): string {
  if (pct === null || pct === undefined || Number.isNaN(pct)) return '—';
  return `${Number(pct.toFixed(decimals))}%`;
}

export function formatDateTime(isoString: string | undefined, lang: Language): string {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return new Intl.DateTimeFormat(lang === 'ar' ? 'ar-EG' : 'en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date);
}

export function getCategoryLabel(slug: string, lang: Language, fallback?: string): string {
  const entry = CATEGORY_LABELS[slug];
  if (entry) return entry[lang];
  return fallback || slug.replace(/_/g, ' ');
}

export function getSubcategoryLabel(sub: string, lang: Language): string {
  const entry = SUBCATEGORY_LABELS[sub];
  if (entry) return entry[lang];
  return sub.replace(/_/g, ' ');
}

export function getStoreLabel(store: string, lang: Language): string {
  const key = store.toLowerCase();
  const entry = STORE_LABELS[key];
  if (entry) return entry[lang];
  return store;
}

export function getFacetLabel(facetKey: string, lang: Language): string {
  const entry = FACET_LABELS[facetKey];
  if (entry) return entry[lang];
  return facetKey
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * Formats normalized facet/spec values (`rtx_4050` -> `RTX 4050`, `16gb` -> `16 GB`, `6.7in` -> `6.7"`).
 */
export function formatSpecValue(facetKey: string, rawValue: string, lang: Language): string {
  if (!rawValue) return '—';
  if (facetKey === 'subcategory') return getSubcategoryLabel(rawValue, lang);
  if (facetKey === 'store') return getStoreLabel(rawValue, lang);
  if (facetKey === 'brand') {
    const upperBrands = new Set(['hp', 'lg', 'msi', 'jbl', 'tcl', 'aoc', 'esr', 'jac', 'ata', 'ibm', 'zte']);
    if (upperBrands.has(rawValue.toLowerCase())) {
      return rawValue.toUpperCase();
    }
    return rawValue
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (c) => c.toUpperCase());
  }

  if (rawValue === 'not_applicable') {
    return lang === 'ar' ? 'غير محدد' : 'N/A';
  }
  if (rawValue === 'integrated') {
    return lang === 'ar' ? 'مدمج (Integrated)' : 'Integrated';
  }

  // Storage / RAM formatting (e.g. 16gb -> 16 GB, 512gb -> 512 GB, 1tb -> 1 TB)
  if (/^\d+(\.\d+)?(gb|mb|tb)$/i.test(rawValue)) {
    return rawValue.replace(/^(\d+(?:\.\d+)?)(gb|mb|tb)$/i, (_, n, unit) => `${n} ${unit.toUpperCase()}`);
  }

  // Screen size (e.g. 15.6in -> 15.6", 46mm -> 46 mm)
  if (/^\d+(\.\d+)?in$/i.test(rawValue)) {
    return `${rawValue.slice(0, -2)}"`;
  }
  if (/^\d+(\.\d+)?mm$/i.test(rawValue)) {
    return `${rawValue.slice(0, -2)} mm`;
  }

  // Refresh rate (e.g. 120hz -> 120 Hz)
  if (/^\d+hz$/i.test(rawValue)) {
    return `${rawValue.slice(0, -2)} Hz`;
  }

  // Resolution / Network uppercase tokens
  if (['fhd', 'qhd', 'uhd', 'hd', '4k', '5k', '8k', '4g', '5g'].includes(rawValue.toLowerCase())) {
    return rawValue.toUpperCase();
  }
  if (rawValue.toLowerCase() === 'wifi') {
    return 'Wi-Fi';
  }

  // CPU / GPU / Color snake_case cleanup
  return rawValue
    .replace(/_/g, ' ')
    .replace(/\b(rtx|gtx|rx|mx|m1|m2|m3|m4|m5|m6|i3|i5|i7|i9)\b/gi, (m) => m.toUpperCase())
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function normalizeBrandKey(brand: string | null | undefined): string {
  if (!brand) return '';
  return brand.trim().toLowerCase().replace(/[\s-]+/g, '_');
}

export function cleanProductText(text: string | null | undefined): string {
  if (!text) return '';
  return text.replace(/\u00C2/g, '').trim();
}
