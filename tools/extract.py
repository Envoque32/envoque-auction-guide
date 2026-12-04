"""Tenant Handbook: per-page text geometry. 13 PDF pages: p1 cover single (595x842), p2-12 real spreads (1190x842), p13 back single."""
import pymupdf, json, os
d=pymupdf.open('src/auction.pdf')
out=[]
def ink(page_raw):
    m={}
    for b in page_raw['blocks']:
        for l in b.get('lines',[]):
            ch=[c for s in l['spans'] for c in s['chars'] if c['c'].strip()!='']
            if ch: m[tuple(round(v,2) for v in l['bbox'])]=(min(c['bbox'][0] for c in ch),max(c['bbox'][2] for c in ch))
    return m
for i,p in enumerate(d):
    lines=[]
    inkm=ink(p.get_text('rawdict'))
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            spans=[s for s in l['spans'] if s['text'].strip()!='' or len(l['spans'])==1]
            if not spans: continue
            txt=''.join(s['text'] for s in l['spans'])
            if not txt.strip(): continue
            s0=l['spans'][0]; x0,y0,x1,y1=l['bbox']
            ik=inkm.get(tuple(round(v,2) for v in l['bbox']),(x0,x1))
            lines.append({'t':txt,'x':round(x0,2),'y':round(y0,2),'w':round(x1-x0,2),'iw':round(ik[1]-ik[0],2),'ix':round(ik[0],2),'h':round(y1-y0,2),
              'size':round(s0['size'],2),'font':s0['font'],'color':'#%06x'%s0['color'],'dir':[round(v,3) for v in l['dir']],
              'spans':[{'t':s['text'],'font':s['font'],'size':round(s['size'],2),'color':'#%06x'%s['color'],'x':round(s['bbox'][0],2),'w':round(s['bbox'][2]-s['bbox'][0],2)} for s in l['spans']]})
    out.append({'page':i+1,'w':round(p.rect.width,2),'h':round(p.rect.height,2),'lines':lines})
json.dump(out,open('repo/data/layout_measured.json','w'),ensure_ascii=False)
print('pages',len(out),'lines',sum(len(p['lines']) for p in out))
