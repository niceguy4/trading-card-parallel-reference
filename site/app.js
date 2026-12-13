'use strict';
const $ = id => document.getElementById(id);
const repo = 'https://github.com/niceguy4/trading-card-parallel-reference';
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
}[c]));
const external = (url, label) => '<a target="_blank" rel="noopener noreferrer" href="' + esc(url) + '">' + esc(label) + ' ↗</a>';
const norm = v => String(v).normalize('NFKD').toLowerCase().replace(/[^a-z0-9/]+/g, '');
const upper = v => v[0].toUpperCase() + v.slice(1);
const setName = r => r.set.startsWith(String(r.year)) ? r.set : r.year + ' ' + r.set;
const statusLabel = {verified:'Verified', documented:'Documented', review:'Needs review'};
const links = e => e.examples.filter(x => x.check!=='conflict' && (x.check!=='unavailable'||x.sectionUrl))
  .map(x=>({...x,url:x.check==='image'?x.url:x.sectionUrl||x.url}));
const colorKeys = {
  blue:'#2974dd',green:'#128754',gold:'#d59b1c',orange:'#ef7628',black:'#28262d',silver:'#a4b2be',
  red:'#d7334d',pink:'#f696c8',purple:'#8256c8',cyan:'#10c4d7',sepia:'#a06338',magenta:'#d12b80',
  white:'#f6f5f1',yellow:'#f7d049',teal:'#208e90',hotpink:'#ef347b',powderblue:'#9fcdff',
  aqua:'#2edccc',royalblue:'#1f4baf',rosegold:'#c78875',rose:'#dd7188',limegreen:'#afe254',platinum:'#bec0cb',navyblue:'#1d3370'
};
const facets = {
  manufacturer:'Manufacturer', product:'Product', family:'Parallel / family', color:'Color',
  finish:'Finish', pattern:'Pattern', release:'Release', kind:'Type', variationType:'Variation', status:'Evidence'
};
let records, entries, sources, mode = 'All', limit = 32, matches = [], selected = [], scrollYBefore = 0;
const filters = {};
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('theme').setAttribute('aria-pressed', String(theme === 'dark'));
  try {localStorage.setItem('index-theme', theme);} catch {}
}
let preference;
try {preference = localStorage.getItem('index-theme');} catch {}
setTheme(preference || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
$('theme').onclick = () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

function values(e,key) {return key === 'release' ? e.releases.map(setName) : [e[key]].filter(Boolean);}
function initFilters() {
  for (const [key,title] of Object.entries(facets)) {
    const label = document.createElement('label');
    label.textContent = title;
    const sel = document.createElement('select');
    sel.id = 'filter-' + key;
    sel.add(new Option('Any',''));
    const options = [...new Set(records.flatMap(e => values(e,key)))].sort((a,b)=>a.localeCompare(b));
    if (key === 'release') options.reverse();
    for (const v of options) sel.add(new Option(key === 'status' ? statusLabel[v] : upper(v),v));
    sel.onchange = () => {if(key==='status' && mode==='Needs review') mode='All'; filter();};
    label.append(sel);
    $('filters').append(label);
    filters[key] = sel;
  }
  for (const name of ['All','Parallels','Photos','Source links','Needs review']) {
    const button = document.createElement('button');
    button.textContent = name;
    button.onclick = () => {mode = name; if(name==='Needs review'||filters.status.value==='review') filters.status.value=''; filter();};
    $('modes').append(button);
  }
  $('filtersToggle').onclick = () => {
    $('filters').hidden = !$('filters').hidden;
    $('filtersToggle').setAttribute('aria-expanded',String(!$('filters').hidden));
    updateFilters();
  };
  $('q').oninput = filter;
  $('reset').onclick = reset;
  $('order').onchange = filter;
  $('more').onclick = () => {limit += 32; draw(); tray();};
  addEventListener('keydown',ev => {
    if (ev.key==='/' && !$('catalog').hidden && !['SELECT','INPUT'].includes(ev.target.tagName)) {
      ev.preventDefault(); $('q').focus();
    }
  });
}
function reset() {
  mode='All'; $('q').value=''; $('order').value='featured';
  for (const el of Object.values(filters)) el.value='';
  filter();
}
function updateFilters() {
  const count = Object.values(filters).filter(x=>x.value).length;
  $('filtersToggle').textContent = 'Filters' + (count ? ' ('+count+')' : '') + ($('filters').hidden ? ' +' : ' −');
  $('reset').hidden = !count && !$('q').value && mode==='All';
}
function filter() {
  updateFilters();
  for (const b of $('modes').children) b.setAttribute('aria-pressed',String(b.textContent===mode));
  const terms = $('q').value.trim().split(/\s+/).map(norm).filter(Boolean);
  const serials = terms.filter(t=>/^\/\d+$/.test(t));
  matches = records.filter(e => {
    if (e.status==='review' && mode!=='Needs review' && filters.status.value!=='review') return false;
    if (mode==='Parallels' && e.kind!=='parallel' || mode==='Photos' && !e.images.length ||
        mode==='Source links' && !links(e).length || mode==='Needs review' && e.status!=='review') return false;
    if (!terms.every(t=>serials.includes(t) || e.index.includes(t) || e.cues.some(c=>norm(c).includes(t)))) return false;
    if (serials.length && !e.releases.some(r=>r.serial && (!filters.release.value || setName(r)===filters.release.value)
        && serials.includes('/'+r.serial) && terms.filter(t=>/^\d{4}$/.test(t)).every(t=>String(r.year)===t))) return false;
    return Object.entries(filters).every(([k,s])=>!s.value || values(e,k).includes(s.value));
  });
  const direct = matches.filter(e=>terms.every(t=>serials.includes(t)||e.index.includes(t)));
  if (direct.length) matches=direct;
  const order = $('order').value;
  matches.sort((a,b) => (order==='newest' ? b.year-a.year : order==='featured' ? b.rank-a.rank : 0) || a.name.localeCompare(b.name));
  limit = 32;
  draw(); tray();
}
function pick(e) {
  const on = selected.includes(e.id);
  return '<button data-pick="'+e.id+'" aria-pressed="'+on+'" aria-label="Compare '+esc(e.name)+'">'+
    (on?'✓ Selected':'+ Compare')+'</button>';
}
function media(e) {
  const pic=e.images[0];
  if (pic) return '<div class="media photo"><img loading="lazy" src="'+pic.path+'" alt="'+esc(pic.alt)+'"><span class="tag">'+e.images.length+' views</span></div>';
  const hue = colorKeys[norm(e.color)];
  return '<div class="media key" style="--hue:'+(hue||'var(--neutral)')+'">'+
    '<span class="notation">'+(hue?'Color key':'No photo')+'</span>'+
    '<strong>'+esc(hue?e.color:e.pattern||e.finish||e.kind)+'</strong>'+
    '<span class="notation">'+esc(hue?(e.pattern||e.finish||''):'')+'</span></div>';
}
function tile(e) {
  const link = links(e)[0];
  return '<article><a class="summaryLink" href="#/entry/'+e.id+'">'+media(e)+
    '<div class="label"><small>'+esc(e.product||e.manufacturer||upper(e.kind))+'</small><h2>'+esc(e.name)+'</h2>'+
    '<span class="badge '+e.status+'">'+esc(e.status==='review'?'Needs review':upper(e.kind))+'</span></div></a>'+
    '<div class="actions">'+(link?external(link.url,'Reference'):'<span>'+(e.images.length?'On file':'Photo needed')+'</span>')+pick(e)+'</div></article>';
}
function draw() {
  $('results').textContent=matches.length+' '+(matches.length===1?'entry':'entries');
  $('gallery').innerHTML=matches.slice(0,limit).map(tile).join('') ||
    '<p class="empty">No matching entries. <button data-clear>Clear filters</button></p>';
  $('more').hidden = matches.length<=limit;
  $('more').textContent='Show more · '+(matches.length-limit)+' remaining';
}
function imageButton(e,i) {
  const p=e.images[i];
  return '<button class="expand" data-zoom="'+e.id+':'+i+'" aria-label="Enlarge '+esc(p.alt)+'"><img src="'+p.path+'" alt="'+esc(p.alt)+'"><span>'+esc(upper(p.view))+' ⤢</span></button>';
}
function imageCredit(p) {
  return esc(p.credit)+' · '+external(p.rightsUrl,p.license);
}
function list(items) {return '<ul>'+items.map(v=>'<li>'+v+'</li>').join('')+'</ul>';}
function detail(e,compare=false) {
  const visual=e.images.length?
    '<div class="pictures">'+e.images.map((p,i)=>'<figure>'+imageButton(e,i)+'<figcaption>'+imageCredit(p)+'</figcaption></figure>').join('')+'</div>':
    media(e)+'<p class="muted">No cleared photo on file.'+(e.examples.length?' External references are not verified photo matches.':'')+'</p>';
  const ref = e.examples.length?'<h3>External examples</h3>'+list(e.examples.map(a=>
    (a.check==='conflict'?esc(a.label)+' · conflict':external(a.check==='image'?a.url:a.sectionUrl||a.url,a.label)+(a.check==='unavailable'?' (archive file unavailable at check; guide section linked)':''))+' · '+esc(sources.get(a.source).title.split(' — ')[0]))) : '';
  const releaseRows = [...e.releases].sort((a,b)=>b.year-a.year).map(r =>
    '<li><span>'+esc(setName(r))+' '+r.sources.map(id=>external(sources.get(id).url,'Source')).join(' ')+(r.scopeNote?'<br><span class="review">'+esc(r.scopeNote)+'</span>':'')+'</span><b>'+
    (r.serial===null?'—':'/'+r.serial)+'</b></li>').join('');
  const facts=['manufacturer','product','family','color','finish','pattern',...(e.kind==='variation'?['variationType']:[])].map(k=>
    '<div><dt>'+esc(facets[k])+'</dt><dd>'+esc(e[k]||'—')+'</dd></div>').join('');
  return '<section class="record"><div class="title"><small>'+esc(e.kind)+' · <span class="'+e.status+'">'+statusLabel[e.status]+'</span></small>'+
    '<h2><a href="#/entry/'+e.id+'">'+esc(e.name)+'</a></h2>'+(compare?'':pick(e))+'</div>'+
    '<div class="body"><div>'+visual+ref+'</div><div><h3>Identification</h3>'+
    (e.status==='review'?'<p class="review">Research lead only. Do not use as an identification target.</p>':'')+
    (e.cues.length?list(e.cues.map(esc)):'<p>Visual details not yet confirmed.</p>')+
    '<dl>'+facts+'</dl>'+(e.aliases.length?'<p>Also indexed as: '+esc(e.aliases.join(' · '))+'</p>':'')+
    '<h3>Releases & numbering</h3>'+(releaseRows?'<ul class="releases">'+releaseRows+'</ul><p class="muted">— No serial denominator recorded. Never infer a print run from another set.</p>':'<p>Release not confirmed.</p>')+
    '<h3>Sources</h3>'+list(e.sources.map(id=>external(sources.get(id).url,sources.get(id).title)))+
    '<p class="muted">'+esc(e.id)+' · '+external(repo+'/issues/new?template=correction.md&title='+encodeURIComponent('Correction: '+e.id),'Suggest correction')+'</p></div></div></section>';
}
function tray() {
  $('tray').hidden = !selected.length || location.hash.startsWith('#/compare/');
  $('tray').innerHTML='<span>'+selected.length+' of 2 selected</span>'+(selected.length===2?
    '<a class="primary" href="#/compare/'+selected.join('/')+'">Compare →</a>':'<span>Choose another</span>')+'<button id="deselect" data-deselect>Clear ×</button>';
  document.querySelectorAll('[data-pick]').forEach(button=>{
    const on=selected.includes(button.dataset.pick);
    button.setAttribute('aria-pressed',String(on));
    button.textContent=on?'✓ Selected':'+ Compare';
    button.disabled = !on && selected.length>=2;
  });
}
function route() {
  const [,type,...ids]=location.hash.split('/');
  if (!$('catalog').hidden && type) scrollYBefore = window.scrollY;
  $('page').hidden=!type; $('catalog').hidden=!!type;
  if ($('viewer').open) $('viewer').close();
  document.title='Parallel Index · Trading Card Parallel Reference';
  if (!type) {draw(); tray(); window.scrollTo(0,scrollYBefore);return;}
  const goBack='<a class="back" href="#/">← Gallery</a>';
  const cards=ids.map(id=>entries.get(id));
  if (type==='entry' && ids.length===1 && cards[0]) {
    document.title=cards[0].name+' · Parallel Index';
    $('page').innerHTML=goBack+detail(cards[0]);
  } else if (type==='compare' && ids.length===2 && ids[0]!==ids[1] && cards.every(Boolean)) {
    selected=ids; document.title='Compare · Parallel Index';
    $('page').innerHTML=goBack+'<h1>Compare<span>.</span></h1><div class="pair">'+cards.map(e=>detail(e,true)).join('')+'</div>';
  } else $('page').innerHTML=goBack+'<p>Entry not found.</p>';
  tray(); window.scrollTo(0,0);
  $('page').querySelector('.back').focus({preventScroll:true});
}
document.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b) return;
  const {pick,zoom,clear,deselect}=b.dataset;
  if (pick) {
    selected=selected.includes(pick)?selected.filter(k=>k!==pick):[...selected,pick].slice(0,2);
    tray();
  } else if (deselect!==undefined) {selected=[]; tray();}
  else if (clear!==undefined) reset();
  else if (zoom) {
    const [id,i]=zoom.split(':');
    const p=entries.get(id).images[i];
    $('viewer').querySelector('figure').innerHTML='<img src="'+p.path+'" alt="'+esc(p.alt)+'"><figcaption>'+esc(p.alt)+' · '+imageCredit(p)+'</figcaption>';
    $('viewer').showModal();
  }
});
$('close').onclick=()=>$('viewer').close();
$('viewer').onclick=ev=>{if(ev.target===$('viewer')) $('viewer').close();};
async function start() {
  const response=await fetch('./reference.json');
  if (!response.ok) throw Error('Catalog not available');
  const data=await response.json();
  sources=new Map(data.sources.map(s=>[s.id,s]));
  $('guide').href=sources.get('sundo').url;
  $('stamp').textContent='Edition '+data.asOf+' · Schema '+data.schemaVersion+' · Independent collector reference';
  records=data.entries;
  const focus=['g-topps-chrome-x-fractor','g-topps-chrome-green-wave-refractor','g-topps-chrome-gold-refractor','g-topps-chrome-blue-refractor'];
  for (const e of records) {
    e.index=[e.id,e.name,e.kind,e.manufacturer,e.product,e.color,e.family,e.finish,e.pattern,...e.aliases,e.variationType,...e.releases.map(setName)].filter(Boolean).map(norm).join(' ');
    e.year=Math.max(0,...e.releases.map(r=>r.year));
    e.rank=e.images.length?100:focus.includes(e.id)?90:(links(e).length?30:0)+(e.manufacturer==='Topps'?20:0)+(e.status==='review'?-80:0)+(e.kind==='parallel'?10:0);
  }
  entries=new Map(records.map(e=>[e.id,e]));
  initFilters(); filter();
  addEventListener('hashchange',route);
  route();
}
start().catch(error=>{console.error(error);$('results').textContent='Could not load the catalog. Reload or download JSON.';});
