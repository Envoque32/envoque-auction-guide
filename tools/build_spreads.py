"""Landlord Handbook builder: turns measured PDF geometry into positioned HTML per printed spread.
Spread = left page (even PDF page) + right page (odd PDF page, offset +PW). Cover/back are single.
Text stays real HTML (selectable, searchable, screen-reader friendly). Layout == the book."""
import json, html, re
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

PW,PH=595.28,841.89
L=json.load(open('repo/data/layout_measured.json'))
SP=json.load(open('repo/data/spreads_plan.json'))

# ---- font roles ----
def role(font):
    f=font.split('+')[-1]
    if 'Panchang' in f: return 'pan'
    if 'Ivy' in f:
        if 'ThinIt' in f: return 'ivy-i'
        if 'Thin' in f: return 'ivy'          # upright Thin, stand-in = Light
        if 'Regula' in f: return 'ivy-r'
        return 'ivy-l'
    if 'Extrabld' in f or 'ExtraBold' in f: return 'pnw-xb'
    if 'Bold' in f: return 'pnw-b'
    if 'Semibold' in f: return 'pnw-sb'
    if 'Medium' in f: return 'pnw-m'
    if 'Light' in f: return 'pnw-l'
    if 'RegularI' in f or 'Italic' in f: return 'pnw-i'
    return 'pnw'
FILES={'pnw-xb':'ProximaNovaWide-Bold.otf','pnw':'ProximaNovaWide-Regular.otf','pnw-b':'ProximaNovaWide-Bold.otf','pnw-sb':'ProximaNovaWide-Semibold.otf',
 'pnw-m':'ProximaNovaWide-Regular.otf','pnw-l':'ProximaNovaWide-Regular.otf','pnw-i':'ProximaNovaWide-Regular.otf',
 'ivy':'IvyPresto-Headline-Light.otf','ivy-l':'IvyPresto-Headline-Light.otf','ivy-r':'IvyPresto-Headline-Regular.otf','ivy-i':'IvyPresto-Headline-ThinItalic.otf'}
_C={}
def metr(r):
    if r in _C: return _C[r]
    if r=='pan':
        f=instantiateVariableFont(TTFont('fonts_src/Panchang-Variable.ttf'),{'wght':700},inplace=False)
    else: f=TTFont('fonts_src/'+FILES[r])
    _C[r]=(f.getBestCmap(),f['hmtx'],f['head'].unitsPerEm); return _C[r]
def nat_w(txt,r,size):
    cm,hm,upm=metr(r)
    try: return size*sum(hm[cm[ord(c)]][0] for c in txt)/upm
    except KeyError: return None

# tracking CSS applies per class; solve residual per line against measured width
CLS_TR={'pnw-xb':0.016,'pan':-0.035,'pnw':0.0,'pnw-b':0.016,'pnw-sb':0.012,'pnw-m':0.0,'pnw-l':0.0,'pnw-i':0.0,'ivy':-0.02,'ivy-l':-0.02,'ivy-r':-0.02,'ivy-i':0.0}

def span_html(s,pg_off,W,H):
    r=role(s['font']); t=html.escape(s['t']).replace('\t',' ')
    return r,t

def line_html(l,xoff):
    dx,dy=l['dir']
    sp=l['spans']
    r0=role(sp[0]['font'])
    left=(l['x']+xoff)/(PW*2)*100  # percentage of a TWO-page stage; singles handled by caller
    return None

import os
CAL=json.load(open('repo/data/calib.json')) if os.path.exists('repo/data/calib.json') else {}
CUR={'id':None,'i':0}
def build_line(l,x_off,stage_w):
    # U+059A (Hebrew accent) is how the print's font encodes its round bullet: carried as a real bullet (corrections log C1)
    if '\u059a' in l['t']:
        l=dict(l); l['t']=l['t'].replace('\u059a','\u2022'); l['spans']=[dict(sp,t=sp['t'].replace('\u059a','\u2022')) for sp in l['spans']]
    dx,dy=l['dir']
    sp=[s for s in l['spans'] if s['t']!='']
    roles=[role(s['font']) for s in sp]
    r=roles[0]
    size=l['size']
    style=f"left:{(l['x']+x_off)/stage_w*100:.3f}%;top:{l['y']/PH*100:.3f}%;--s:{size};color:{sp[0]['color']};"
    cls=f"ln {r}"
    mixed=len(set((role(s['font']),s['color'],round(s['size'],1)) for s in sp))>1
    txt=''.join(s['t'] for s in sp)
    stripped=txt.rstrip()
    horiz=abs(dx)>=0.9
    if not horiz:
        wm='vertical-rl' if dy>0 else 'vertical-rl;transform:rotate(180deg)'
        style+=f"writing-mode:{wm};"; cls+=" vert"
        body=html.escape(txt).replace('\t',' ')
        return f'<span class="{cls}" style="{style}">{body}</span>'
    if mixed:
        parts=[]
        for s in sp:
            rr=role(s['font'])
            st=f"color:{s['color']};"
            if abs(s['size']-size)>0.4: st+=f"font-size:calc({s['size']} * var(--pt));"
            parts.append(f'<span class="{rr}" style="{st}">{html.escape(s["t"]).replace(chr(9)," ")}</span>')
        body=''.join(parts)
        # pin total width via letter-spacing on the wrapper is unreliable for mixed lines; use measured width as a min-width
        style+=f"width:{l['w']/stage_w*100:.3f}%;"
        return f'<span class="{cls} mix" style="{style}">{body}</span>'
    lead=len(txt)-len(txt.lstrip(' '))
    if lead and 'ix' in l:
        txt=txt.lstrip(' '); stripped=txt.rstrip()
        style=re.sub(r'left:[0-9.]+%',f"left:{(l['ix']+x_off)/stage_w*100:.3f}%",style,count=1)
    body=html.escape(txt).replace('\t',' ')
    # justified body lines: measured width exceeds natural width
    nat=nat_w(stripped.replace('\t',' '),r,size)
    if nat:
        n=len(stripped)
        base=CLS_TR.get(r,0)
        natt=nat+base*size*n
        if ' ' in stripped and r in ('pnw','pnw-b','pnw-xb','pnw-sb','pnw-m','pnw-l','pnw-i') and l.get('iw',l['w'])/max(natt,1)>(1.02 if txt!=stripped else 1.035):
            style+=f"width:{l.get('iw',l['w'])/stage_w*100*1.008:.3f}%;text-align:justify;text-align-last:justify;white-space:pre-wrap;max-height:1.25em;overflow:visible;"
            cls+=" jl"
        elif len(stripped.strip())>2:
            # book width l['w'] is the ink run: solve tracking over the n-1 gaps between glyphs of the trimmed text (no trailing tracking)
            tr=(l.get('iw',l['w'])-nat)/(size*max(n-1,1))
            ck=f"{CUR['id']}:{CUR['i']}"
            if ck in CAL: tr=CAL[ck]
            if abs(tr)<(0.25 if r=='pan' else 0.12): style+=f"letter-spacing:{tr:.5f}em;"
    return f'<span class="{cls}" style="{style}">{body}</span>'

out=[]
for s in SP:
    p=s['pdf']; pg=L[p-1]; CUR['id']=s['id']; CUR['i']=0
    if s['single']:
        _h=[]
        for _i,l in enumerate(pg['lines']):
            CUR['i']=_i; _h.append(build_line(l,0,PW))
        s['html']='\n'.join(_h)
        s['pageHtml']=[s['html']]
        s['bgs']=[f"assets/img/p{p:02d}.jpg"]
    else:
        W2=PW*2
        _h=[]
        for _i,l in enumerate(pg['lines']):
            CUR['i']=_i; _h.append(build_line(l,0,W2))
        s['html']='\n'.join(_h)
        _l=[];_r=[]
        for _i,l in enumerate(pg['lines']):
            CUR['i']=_i
            if l['x']<PW-8 and l['x']+l['iw']>PW+8:
                # A display title that runs across the fold (only 'BUYER ___ MANAGEMENT', p40-41). On phones each page is its own
                # card, so the title is stacked: first word on the left card, the rest on the right card. Desktop keeps the one-line title.
                words=l['t'].split()
                for part,(wtxt,pl) in enumerate([(words[0],_l),(' '.join(words[1:]),_r)]):
                    l2=dict(l); l2['t']=wtxt; l2['spans']=[dict(l['spans'][0],t=wtxt)]
                    l2['x']=l2['ix']=(72.29 if part==0 else 72.29)
                    l2['y']=l['y']+(0 if part==0 else 0)
                    nat=nat_w(wtxt,'pan',l['size']) or l['iw']/2
                    l2['w']=l2['iw']=nat+(-0.035*l['size']*(len(wtxt)-1))
                    # 593pt of MANAGEMENT cannot fit one 595pt page at the book's 53pt: size both words to fit the card (measured max 43.2pt)
                    l2['size']=40.0
                    nat2=nat_w(wtxt,'pan',40.0) or l['iw']/2
                    l2['w']=l2['iw']=nat2+(-0.035*40.0*(len(wtxt)-1))
                    pl.append(build_line(l2,0,PW))
                continue
            (_l if l['x']+l['w']/2<PW else _r).append(build_line(l,0 if l['x']+l['w']/2<PW else -PW,PW))
        s['pageHtml']=['\n'.join(_l),'\n'.join(_r)]
        s['bgs']=[f"assets/img/p{p:02d}.jpg"]
        s['halves']=[f"assets/img/p{p:02d}_L.jpg",f"assets/img/p{p:02d}_R.jpg"]
    out.append(s)
json.dump(out,open('repo/data/envoque-auction-guide.spreads.json','w'),ensure_ascii=False)
print('built',len(out),'spreads',sum(s['html'].count('<span class="ln') for s in out),'lines')
