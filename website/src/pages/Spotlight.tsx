import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, SlidersHorizontal, X, TrendingDown, Sparkle, ArrowUpRight, ScanLine } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { useCatalogMeta } from '../context/CatalogMetaContext';
import { formatNumber, formatPrice, getStoreLabel, getCategoryLabel } from '../utils/formatters';
import { CategoryIcon } from '../components/common/CategoryIcon';
import type { PriceDropItem } from '../types/data';

export function Spotlight({ drops }: { drops: PriceDropItem[] }) {
  const { lang } = usePreferences();
  const ar = lang === 'ar';
  const { meta, orderedCategories } = useCatalogMeta();
  const report = useRef<HTMLDialogElement>(null);
  const modal = useRef<HTMLDialogElement>(null);
  const [cat, setCat] = useState('mobile_phones');
  const [budget, setBudget] = useState(20000);
  const [slide, setSlide] = useState(0);
  const deals = drops.filter(d => d.category_slug === 'mobile_phones' && d.previous_price && d.current_price && d.previous_price > d.current_price).slice(0, 4);
  const pick = deals[slide] || deals[0];
  const count = meta ? formatNumber(meta.total_offers) : '…';
  const category = (slug: string, label?: string) => getCategoryLabel(slug, lang, label);
  return <>
    <section className="spot" onPointerMove={e=>{
      if (e.pointerType !== 'mouse') return;
      const box = e.currentTarget.getBoundingClientRect();
      e.currentTarget.style.setProperty('--dx', ((e.clientX-box.left)/box.width-.5)*16+'px');
      e.currentTarget.style.setProperty('--dy', ((e.clientY-box.top)/box.height-.5)*12+'px');
    }}>
      <div className="pitch">
        <div className="eyeline"><i/>{ar ? 'مقارنة أسعار الإلكترونيات في مصر' : 'Egypt • Electronics price tracker'}</div>
        <h1>{ar?'اختار جهازك.':'Find your tech.'}<br/><em>{ar?'وقارن سعره.':'Pay less.'}</em></h1>
        <p>{ar ? 'قارن '+count+' عرض من أمازون ونون ودريم ٢٠٠٠ ودبي فون، وشوف آخر سعر اتسجّل لكل نسخة.' : 'Compare '+count+' offers from Amazon, Noon, Dream 2000 and Dubai Phone in one place.'}</p>
        <div className="hero-actions">
          <Link className="launch" to="/deals">{ar?'شوف العروض':'Explore deals'}<ArrowRight size={18} className="rtl:rotate-180"/></Link>
          <button onClick={()=>modal.current?.showModal()}><SlidersHorizontal size={17}/>{ar?'حدد ميزانيتك':'Shop by budget'}</button>
        </div>
      </div>
      <div className="showcase">
        <div className="orbit" aria-hidden="true"/><Sparkle className="star one" fill="currentColor"/><Sparkle className="star two" fill="currentColor"/>
        <img className="handsets" src="./handsets.svg" alt="" fetchPriority="high"/>
        <div className="ticker" key={slide}>
          {pick ? <Link to={'/product/mobile_phones/'+encodeURIComponent(pick.id_part_1)+'?offer='+encodeURIComponent(pick.full_id)}>
            <span className="tick-label"><TrendingDown size={16}/>{ar?'انخفاض السعر':'Price drop'}</span>
            <b dir="auto">{pick.brand_std} {pick.model_name_std || pick.name}</b>
            <strong>{formatPrice(pick.current_price, lang)}</strong>
            <del>{formatPrice(pick.previous_price, lang)}</del>
          </Link> : <Link to="/category/mobile_phones"><span className="tick-label"><ScanLine size={17}/>{ar?'مقارنة أسعار':'Compare prices'}</span><strong>{ar?'الموبايلات':'Mobile phones'} ↗</strong></Link>}
          {deals.length>1 && <div className="dots">{deals.map((d,i)=><button key={d.full_id} aria-label={(ar?'عرض ':'Offer ')+(i+1)} aria-pressed={i===slide} onClick={()=>setSlide(i)}/>)}</div>}
        </div>
      </div>
    </section>
    <section className="aisle">
      <div className="flex justify-between items-center gap-2 flex-wrap mb-3">
        {meta?.coverage && <button className="order-last text-xs font-bold inline-flex items-center gap-1" style={{color:'var(--accent)'}} onClick={()=>report.current?.showModal()}><ScanLine size={16}/>{ar?'تغطية الأسعار':'Price coverage'}</button>}
      <h2>{ar?'تسوّق حسب القسم':'Shop by category'}</h2>
      </div>
      <dialog ref={report} className="finder" aria-labelledby="coverage-title">
        <button className="float-end p-2" aria-label={ar?'إغلاق':'Close'} onClick={()=>report.current?.close()}><X size={18}/></button>
        <h2 id="coverage-title">{ar?'تغطية الأسعار':'Price coverage'}</h2>
        <p className="text-sm my-3">{ar?'الأسعار المؤكدة يوم':'Prices confirmed on'} {meta?.generated_at_utc.slice(0,10)} (UTC)</p>
        {Object.entries(meta?.coverage || {}).map(([store,v])=><div key={store} className="my-5">
          <b>{getStoreLabel(store, lang)}</b><span dir="ltr" className="float-end text-sm">{formatNumber(v.checked)} / {formatNumber(v.total)}</span>
          <progress aria-label={getStoreLabel(store,lang)} value={v.checked} max={v.total} className="block w-full mt-1 h-3"/>
        </div>)}
        <p className="text-sm">{ar?'باقي العروض بتظهر بآخر سعر معروف. راجع تاريخ كل عرض في صفحة المنتج.':'Other offers show the last known price. Check the date beside each offer on its product page.'}</p>
      </dialog>
      <div className="aisles">
        {orderedCategories.map(c=><Link key={c.slug} to={'/category/'+c.slug}>
          <span><CategoryIcon slug={c.slug} className="w-6 h-6"/></span>
          <strong>{category(c.slug,c.label)}</strong>
          <small>{formatNumber(c.product_count)} {ar?'منتج':'products'}</small>
          <ArrowUpRight size={15} className="peek"/>
        </Link>)}
      </div>
    </section>
    <dialog ref={modal} className="finder" aria-labelledby="budget-title">
      <button className="float-end p-2" onClick={()=>modal.current?.close()} aria-label={ar?'إغلاق':'Close'}><X size={20}/></button>
      <h2 id="budget-title">{ar?'حدد ميزانيتك':'Shop by budget'}</h2>
      <div className="grid grid-cols-2 gap-2 my-6">{orderedCategories.map(c=><button key={c.slug} aria-pressed={cat===c.slug} onClick={()=>setCat(c.slug)}><CategoryIcon slug={c.slug}/>{category(c.slug,c.label)}</button>)}</div>
      <label htmlFor="max">{ar?'أقصى سعر':'Maximum price'} <b className="float-end">{formatPrice(budget,lang)}</b></label>
      <input id="max" type="range" min="500" max="150000" step="500" value={budget} onChange={e=>setBudget(+e.target.value)} className="w-full my-5"/>
      <Link className="launch" to={'/category/'+cat+'?max_price='+budget} onClick={()=>modal.current?.close()}>{ar?'اعرض المنتجات':'Show products'}<ArrowRight className="rtl:rotate-180" size={17}/></Link>
    </dialog>
  </>;
}
