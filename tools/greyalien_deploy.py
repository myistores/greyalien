import copy,argparse,zipfile,json,html,posixpath,re,io,hashlib,xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from PIL import Image
import mistune

def deploy(base,editorial,out,date):
 with zipfile.ZipFile(base) as b,zipfile.ZipFile(editorial) as e:
  assert b.testzip() is None and e.testzip() is None
  names=set(b.namelist()); changes={}
  def read(n):return b.read(n).decode('utf-8')
  def j(n):return json.loads(read(n))
  def put(n,v):changes[n]=v.encode() if isinstance(v,str) else v
  def pj(n,v):put(n,json.dumps(v,ensure_ascii=False,indent=2)+'\n')
  def insert(n,marker,value):
   s=read(n);assert s.count(marker)==1,(n,marker);put(n,s.replace(marker,marker+value,1))
  m=json.loads(e.read('integration-manifest.json')); seo=json.loads(e.read(m['seo'])); g=json.loads(e.read(m['graph_manifest'])); entity=g['proposed_entity']; eid=entity['id']; dest=m['destination']; slug=seo['slug']; title=seo['title']; desc=seo['description']; esc=html.escape
  assert dest not in names and all(x in names for x in m['related_articles'])
  assets={}
  for a in m['assets']:
   raw=e.read(a['source']); im=Image.open(io.BytesIO(raw));assert list(im.size)==a['dimensions'];im.verify();assert a['destination'] not in names;put(a['destination'],raw);assets[a['destination'].split('-')[-1].split('.')[0]]=a
  def img(k):return '../'+assets[k]['destination']
  def alt(k):return esc(assets[k]['alt'],quote=True)
  md=e.read(m['article']).decode(); body=mistune.html(md); body=re.sub(r'^<h1>.*?</h1>\s*','',body,count=1,flags=re.S)
  for f in m['inline_figures']:
   k=f['asset'].split('-')[-1].split('.')[0]; marker=mistune.html('## '+f['after_section']).strip(); assert body.count(marker)==1
   start=body.index(marker)+len(marker); end=body.find('<h2>',start); end=len(body) if end<0 else end
   body=body[:end]+f'<figure><img src="{img(k)}" alt="{alt(k)}" style="width:100%;max-width:760px;height:auto" loading="lazy"><figcaption>{alt(k)}</figcaption></figure>'+body[end:]
  spotlight=mistune.html(e.read(m['document_spotlight']).decode()); spotlight=spotlight.replace('<h1>','<h2>').replace('</h1>','</h2>'); spotlight=spotlight.replace(' Display as a responsive linked text panel; do not recreate the scan. Original binary download failed due to DNS resolution in the working container.',''); body=body.replace('<h2>What&#39;s still withheld?</h2>',spotlight+'<h2>What&#39;s still withheld?</h2>') if '<h2>What&#39;s still withheld?</h2>' in body else body.replace("<h2>What's still withheld?</h2>",spotlight+"<h2>What's still withheld?</h2>"); assert 'Original document spotlight' in body
  related=' · '.join(f'<a href="../{esc(p)}">{esc(BeautifulSoup(read(p),"html.parser").h1.get_text())}</a>' for p in m['related_articles'])
  schema={'@context':'https://schema.org','@type':seo['schema_type'],'headline':title,'description':desc,'image':'https://greyalien.com/'+assets['hero']['destination'],'datePublished':date,'mainEntityOfPage':seo['canonical'],'publisher':{'@type':'Organization','name':'GreyAlien'}}
  page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | GreyAlien</title><meta name="description" content="{esc(desc,quote=True)}"><link rel="stylesheet" href="../style.css"><script src="../assets/js/site-config.js"></script><script src="../assets/js/analytics.js" defer></script><link rel="canonical" href="{seo['canonical']}"><meta property="og:type" content="article"><meta property="og:title" content="{esc(title,quote=True)}"><meta property="og:description" content="{esc(desc,quote=True)}"><meta property="og:image" content="{schema['image']}"><meta property="og:url" content="{seo['canonical']}"><script type="application/ld+json">{json.dumps(schema).replace('<','\\u003c')}</script></head><body><header class="topbar"><div class="wrap nav"><a class="brand" href="../index.html">GreyAlien</a><nav class="nav-links"><a href="../categories/latest-uap-news.html">Latest UAP News</a><a href="../categories/research-library.html">Research Library</a></nav></div></header><main class="wrap" style="max-width:920px;padding:2rem 1rem"><article class="prose"><p class="kicker">Government records investigation · {date}</p><h1>{esc(title)}</h1><picture><source media="(max-width:600px)" srcset="{img('mobile')}"><img src="{img('hero')}" alt="{alt('hero')}" style="width:100%;height:auto"></picture><p><small>Conceptual archival illustration; not an original document.</small></p>{body}<h2>Continue exploring</h2><p>{related}</p><p><a href="../entities/entity.html?id={eid}">Connected knowledge graph record</a></p></article></main><footer class="wrap"><a href="../index.html">GreyAlien home</a></footer></body></html>'''
  put(dest,page)
  teaser=desc; thumb=assets['thumbnail']['destination']; card={'id':slug,'title':title,'category':'Government records investigation','url':dest,'image':thumb,'teaser':teaser}
  home=j('data/homepage-editorial.json');home.insert(0,card);pj('data/homepage-editorial.json',home)
  insert('index.html','<div class="discovery-grid" id="featured-editorial">',f'<a class="discovery-card" data-feature="{slug}" href="{dest}"><img alt="{alt("thumbnail")}" loading="lazy" src="{thumb}"/><div><p class="kicker">Government records investigation</p><h3>{esc(title)}</h3><p>{esc(teaser)}</p><span class="enter">Explore →</span></div></a>')
  insert('categories/latest-uap-news.html','<div class="news-feature-grid">',f'<article class="news-entry news-card" data-category="government" data-knowledge-permanence="permanent" data-news-status="current" data-published="{date}" id="{slug}"><h2><a href="../{dest}">{esc(title)}</a></h2><p class="news-meta">{date} · Government records investigation</p><figure class="news-image"><img src="../{thumb}" alt="{alt("thumbnail")}" loading="lazy"></figure><p>{esc(teaser)}</p></article>')
  insert('categories/research-library.html','<div class="prose">',f'<article class="research-entry" data-knowledge-permanence="permanent"><p class="research-type">Government Records Investigation · Permanent</p><h2><a href="../{dest}">{esc(title)}</a></h2><p>{esc(teaser)}</p><p><a href="../entities/entity.html?id={eid}">Connected record</a></p></article>')
  idx=j('data/entity-index.json'); ri=j('data/relationship-index.json'); gm=j('data/graph-manifest.json'); rc=j('data/related-content.json'); ids={x['id'] for x in idx['entities']}; vocab={r['type'] for rs in ri['incoming'].values() for r in rs}; assert eid not in ids
  rels=[{'type':('references_person' if x['id'] in ('jake-barber','eric-burlison') else 'references_topic'),'target':x['id']} for x in g['existing_targets']]; deferred=[r for r in rels if r['target'] not in ids]; rels=[r for r in rels if r['target'] in ids]; assert all(r['target'] in ids and r['type'] in vocab for r in rels),[(r,r['target'] in ids,r['type'] in vocab) for r in rels]
  entity.update(relationships=rels,relatedEntities=[r['target'] for r in rels],articleUrl='/'+dest,imageUrl='/'+assets['hero']['destination'],verificationStatus='Official collection and selected documents reviewed in editorial register; final dispositions, opening date and FOIA delays not independently established.',researchGaps=g['pending_entity_review']);pj('data/entities/'+eid+'.json',entity)
  idx['entities'].append({k:entity[k] for k in ('id','type','name','summary')});pj('data/entity-index.json',idx)
  for r in rels:
   t=r['target'];ri['incoming'].setdefault(t,[]).append({'source':eid,'type':r['type'],'meta':r}); c=gm['connectionCounts'][t];c['incoming']+=1;c['total']+=1;rc['referencedIn'].setdefault(t,[]).append({'id':eid,'type':entity['type'],'name':entity['name'],'relationshipType':r['type'],'role':'','context':''})
  gm['connectionCounts'][eid]={'incoming':0,'outgoing':len(rels),'total':len(rels)};gm['entityCount']+=1;gm['relationshipCount']+=len(rels)
  for n,v in [('relationship-index',ri),('graph-manifest',gm),('related-content',rc)]:pj('data/'+n+'.json',v)
  pj('data/news/'+date+'-'+slug+'.json',{'id':slug,'title':title,'type':'government-records-investigation','date':date,'summary':desc,'news_page':dest,'research_pages':[dest],'related_entities':[eid]+entity['relatedEntities'],'verification_note':entity['verificationStatus']})
  s=read('sitemap.xml').replace('</urlset>',f'<url><loc>{seo["canonical"]}</loc><lastmod>{date}</lastmod></url>\n</urlset>');ET.fromstring(s);put('sitemap.xml',s)
  put('V23.6D.39_EDITORIAL_VALIDATION.md',e.read('validation.md'));put('V23.6D.39_FACEBOOK.md',e.read(m['campaign']));put('V23.6D.39_SOURCES.md',e.read('sources.md'));put('tools/greyalien_deploy.py',open(__file__,'rb').read())
  assert all(r['type'] in j('data/schema/relationship-vocabulary.json') for r in rels)
  allnames=names|changes.keys(); soup=BeautifulSoup(page,'html.parser'); assert soup.h1.get_text()==title;json.loads(soup.find('script',type='application/ld+json').string)
  for tag in soup.find_all(['a','img','source','link','script']):
   u=tag.get('href') or tag.get('src') or tag.get('srcset');
   if not u or urlsplit(u).scheme or u.startswith('#'):continue
   p=posixpath.normpath(posixpath.join(posixpath.dirname(dest),urlsplit(u).path));assert p in allnames,(u,p)
  for n,v in changes.items():
   if n.endswith('.json'):json.loads(v)
  report=f'Baseline entries: {len(b.namelist())}. Modified/new entries before report: {len(changes)}. New entity: {eid}; {len(rels)} validated targets and relationship types. Inherited unresolved relationships: {gm["unresolvedRelationshipCount"]}; inherited index/manifest count discrepancy preserved. Original article source limitations preserved. Pending entities deferred rather than creating unapproved records. Disclosure infographic and linked original document spotlight integrated. Existing analytics scripts reused. Static links, images, JSON, sitemap and archive integrity checked. Browser and live deployment not certified. Publication date set to planned date {date}; adjust if publication delayed. TinyURL deferred. Deferred unindexed targets: {deferred}. No full graph rebuild.\n'
  put('V23.6D.39_VALIDATION.md',report);put('README_DEPLOY.txt','GreyAlien V23.6D.39 — deploy complete archive to repository root after reviewing validation report. Smoke-test homepage, article, news, research and entity page.\n'+report)
  with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as o:
   for info in b.infolist():
    if info.filename not in changes:o.writestr(copy.copy(info),b.read(info.filename))
   for n,v in changes.items():o.writestr(n,v)
  with zipfile.ZipFile(out) as o:
   assert o.testzip() is None;assert set(o.namelist())==allnames|{'V23.6D.39_VALIDATION.md','README_DEPLOY.txt'};assert all(o.read(n)==b.read(n) for n in names-changes.keys());print(report, 'Final entries:',len(o.namelist()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('editorial');p.add_argument('output');p.add_argument('--date',required=True);a=p.parse_args();deploy(a.baseline,a.editorial,a.output,a.date)
