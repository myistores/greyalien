#!/usr/bin/env python3
"""Refresh discovery homepage metrics and static editorial fallback from manifest."""
from pathlib import Path
import json, re, html
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'index.html'; s=p.read_text(); data=ROOT/'data'
es=json.loads((data/'entity-index.json').read_text())['entities']
counts=[len(es),len(set(e['type'] for e in es)),sum(e['type']=='person' for e in es),sum(e['type']=='hearing' for e in es),len(json.loads((data/'podcasts/episode-index.json').read_text())['episodes']),len(json.loads((data/'podcasts/podcast-index.json').read_text())['podcasts'])]
labels=['Entities','Entity types','People','Hearings','Podcast episodes','Podcast series']
for label,value in zip(labels,counts):
 s=re.sub(r'<strong>[\d,]+</strong><span>'+re.escape(label)+r'</span>',f'<strong>{value:,}</strong><span>{label}</span>',s,count=1)
items=json.loads((data/'homepage-editorial.json').read_text())
def card(i):
 i={k:html.escape(str(v),quote=True) for k,v in i.items()}
 return '<a class="discovery-card" data-feature="{id}" href="{url}"><img alt="" loading="lazy" src="{image}"/><div><p class="kicker">{category}</p><h3>{title}</h3><p>{teaser}</p><span class="enter">Explore →</span></div></a>'.format(**i)
for id,rows in [('featured-editorial',items[:4]),('recent-editorial',items[4:])]:
 pattern=r'(<div[^>]*id="'+id+r'"[^>]*>).*?(</div></div></section>|</div><p><a href="categories/latest-uap-news.html")'
 # Match the closing grid using the known card structure, leaving section wrapper intact.
 pattern=r'(<div[^>]*id="'+id+r'"[^>]*>)(?:<a class="discovery-card".*?</a>)+(?=</div>)'
 s,n=re.subn(pattern,lambda m:m.group(1)+''.join(card(i) for i in rows),s,count=1,flags=re.S)
 if n!=1: raise SystemExit('Editorial grid not found: '+id)
p.write_text(s)
