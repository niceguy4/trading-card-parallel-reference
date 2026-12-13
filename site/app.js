'use strict';
const $ = id => document.getElementById(id);
const norm = v => String(v).normalize('NFKD').toLowerCase().replace(/[^a-z0-9/]+/g,'');
const setName = r => r.set.startsWith(String(r.year)) ? r.set : r.year+' '+r.set;
const filters = {};
const facets = {manufacturer:'Manufacturer',product:'Product',family:'Family',color:'Color',finish:'Finish',pattern:'Pattern',release:'Release'};
const preference = (k, fallback) => {try {return localStorage.getItem(k) ?? fallback;} catch {return fallback;}};
function remember(k,v) {try {localStorage.setItem(k,v);} catch {}}
let records, sources, guideCount, active, side;
let enabled = preference('guide-images','off') === 'on';
function node(tag,text,cls) {
  const el = document.createElement(tag);
  if (text) el.textContent=text;
  if (cls) el.className=cls;
  return el;
}
function link(url,label) {
  const el=node('a',label);
  el.href=url; el.target='_blank'; el.rel='noopener noreferrer';
  return el;
}
function theme(value) {
  document.documentElement.dataset.theme=value;
  $('theme').setAttribute('aria-pressed',String(value==='dark'));
}
theme(preference('index-theme',matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));
$('theme').onclick=()=>{
  const value=document.documentElement.dataset.theme==='dark'?'light':'dark';
  theme(value); remember('index-theme',value);
};
function values(e,key) {return key==='release'?e.releases.map(setName):[e[key]].filter(Boolean);}
function setup() {
  for (const [key,title] of Object.entries(facets)) {
    const label=node('label',title);
    const select=node('select');
    const options=[...new Set(records.flatMap(e=>values(e,key)))].sort((a,b)=>a.localeCompare(b));
    if (key==='release') options.reverse();
    select.id='filter-'+key;
    select.add(new Option('Any',''));
    for (const v of options) select.add(new Option(v,v));
    select.onchange=draw;
    label.append(select); $('filters').append(label); filters[key]=select;
  }
  $('filtersToggle').onclick=()=>{
    $('filters').hidden=!$('filters').hidden;
    $('filtersToggle').setAttribute('aria-expanded',String(!$('filters').hidden));
  };
  $('q').oninput=draw;
  $('reset').onclick=()=>{
    $('q').value='';
    for (const el of Object.values(filters)) el.value='';
    draw();
  };
  $('load').onclick=()=>{
    enabled=!enabled;
    remember('guide-images',enabled?'on':'off');
    draw();
  };
  addEventListener('keydown',ev=>{
    if(ev.key==='/' && !$('viewer').open && !['SELECT','INPUT'].includes(ev.target.tagName)) {
      ev.preventDefault(); $('q').focus();
    }
  });
  $('close').onclick=()=>$('viewer').close();
  $('viewer').onclick=ev=>{if(ev.target===$('viewer')) $('viewer').close();};
  $('flip').onclick=()=>openImage(active,(side+1)%(active.images.length||active.previews.length));
}
function openImage(e,i=0) {
  active=e; side=i;
  const pic=e.images[i], preview=e.previews[i];
  const views=e.images.length||e.previews.length;
  $('name').textContent=e.name;
  $('large').src=pic?pic.path:preview.previewUrl;
  $('large').alt=pic?pic.alt:preview.label;
  $('credit').replaceChildren();
  if(pic) {
    $('credit').append(pic.credit+' · ',link(pic.rightsUrl,pic.license+' ↗'));
  } else {
    $('credit').append(preview.label+' · ',link(preview.previewUrl,'Beckett ↗'),' · ',link(preview.sectionUrl,'Sundocollectables ↗'));
  }
  $('flip').hidden=views<2;
  if(views>1) $('flip').textContent=pic?'Show '+e.images[(i+1)%views].view:'Next image · '+(i+1)+' / '+views;
  if(!$('viewer').open) $('viewer').showModal();
}
function byline(e) {
  const product=e.product||e.manufacturer||'';
  const year=e.preview?.label.match(/^\d{4}(?:–\d\d)?(?= ·)/)?.[0];
  return [year,product].filter(Boolean).join(' ');
}
function nameOnly(e) {
  const row=node('div');
  const ref=e.examples.find(x=>x.check!=='conflict');
  const url=ref?.sectionUrl||ref?.url||sources.get(e.sources[0]).url;
  row.append(link(url,e.name+' ↗'),node('small',e.product||e.manufacturer||''));
  return row;
}
function tile(e) {
  const article=node('article'), btn=node('button',null,'zoom'), img=node('img');
  const pic=e.images[0], caption=node('div',null,'caption'), sub=node('small');
  btn.setAttribute('aria-label','Enlarge '+e.name);
  btn.onclick=()=>openImage(e);
  img.alt=pic?pic.alt:e.preview.label;
  img.loading=pic?'eager':'lazy'; img.decoding='async'; img.referrerPolicy='no-referrer';
  img.onerror=()=>{
    if(!article.isConnected) return;
    article.remove();
    $('names').prepend(nameOnly(e)); $('missing').hidden=false;
    updateMissing();
  };
  img.src=pic?pic.path:e.preview.previewUrl;
  btn.append(img);
  sub.append(byline(e));
  if(!pic && e.previews.length>1) sub.append(' · '+e.previews.length+' views');
  if(!pic) sub.append(byline(e)?' · ':'',link(e.preview.previewUrl,'Beckett'));
  caption.append(node('h2',e.name),sub);
  article.append(btn,caption);
  return article;
}
function updateMissing() {
  $('missingTitle').textContent=$('names').childElementCount+' without a displayed image';
}
function draw() {
  const pairs=Object.entries(filters).filter(([,s])=>s.value);
  const terms=$('q').value.trim().split(/\s+/).map(norm).filter(Boolean);
  const serials=terms.filter(t=>/^\/\d+$/.test(t));
  const years=terms.filter(t=>/^\d{4}$/.test(t));
  const matches=records.filter(e=>{
    if(!terms.every(t=>serials.includes(t)||e.index.includes(t))) return false;
    if(!pairs.every(([key,s])=>values(e,key).includes(s.value))) return false;
    if(!serials.length) return true;
    return e.releases.some(r=>r.serial && serials.includes('/'+r.serial) &&
      (!filters.release.value||setName(r)===filters.release.value) && years.every(y=>String(r.year)===y));
  });
  const count=matches.reduce((n,e)=>n+e.previews.length,0);
  $('load').hidden=!guideCount || (!count&&!enabled);
  $('load').textContent=enabled?'Hide Beckett images':'Load '+count+' Beckett image'+(count===1?'':'s');
  $('load').title='Request guide examples directly from Beckett. This browser remembers your choice.';
  $('load').setAttribute('aria-pressed',String(enabled));
  $('filtersToggle').textContent=pairs.length?'Filters ('+pairs.length+')':'Filters';
  $('reset').hidden=!terms.length&&!pairs.length;
  $('results').textContent=matches.length===0?'No matches':matches.length+(matches.length===1?' entry':' entries');
  const gallery=document.createDocumentFragment(), names=document.createDocumentFragment();
  for(const e of matches) {
    if(e.images.length || enabled&&e.preview) gallery.append(tile(e));
    else names.append(nameOnly(e));
  }
  $('gallery').replaceChildren(gallery);
  $('names').replaceChildren(names);
  $('missing').hidden=!$('names').childElementCount;
  updateMissing();
}
async function start() {
  const response=await fetch('./reference.json');
  if(!response.ok) throw Error('Catalog unavailable');
  const data=await response.json();
  sources=new Map(data.sources.map(s=>[s.id,s]));
  $('guide').href=sources.get('sundo').url;
  records=data.entries.filter(e=>e.status!=='review');
  const featured=['g-topps-chrome-blue-refractor','g-topps-chrome-blue-wave-refractor','g-topps-chrome-green-refractor','g-topps-chrome-green-wave-refractor','g-topps-chrome-x-fractor','g-topps-chrome-prism-refractor','g-topps-chrome-gold-refractor','g-topps-chrome-gold-wave-refractor'];
  for(const e of records) {
    e.previews=e.examples.filter(x=>x.previewUrl&&x.check!=='conflict');
    e.preview=e.previews[0];
    e.index=[e.name,e.kind,e.manufacturer,e.product,e.color,e.family,e.finish,e.pattern,e.variationType,...e.aliases,...e.releases.map(setName)].filter(Boolean).map(norm).join(' ');
    e.rank=featured.includes(e.id)?featured.indexOf(e.id):e.product==='Topps Chrome'?10:e.manufacturer==='Topps'?11:e.kind==='parallel'?12:13;
  }
  records.sort((a,b)=>a.rank-b.rank||(a.product||'').localeCompare(b.product||'')||a.name.localeCompare(b.name));
  guideCount=records.filter(e=>e.preview).length;
  setup(); draw();
}
start().catch(error=>{console.error(error);$('results').textContent='Catalog unavailable. Please reload.';});
