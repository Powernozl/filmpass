"""Eigene Plakate für die Dune-Filme. Alles selbst gezeichnet: Dünen, Bauten, Sonnen.
Keine Vorlagen aus echten Plakaten, keine Figuren, Logos oder Filmbilder. Schrift Anton (OFL), in Pfade umgewandelt.
Aufruf: python3 tools/plakate.py > plakate.js"""
import json,math,random,os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
F=TTFont(H+'/fonts/anton-latin-400-normal.woff2');G=F.getGlyphSet();C=F.getBestCmap();U=F['head'].unitsPerEm
def text(t,x,y,w=None,h=None,c='#000',sp=0):
    """Text als Pfad; y ist die Grundlinie, w/h Zielbreite und Versalhöhe (streckt bewusst)."""
    cap=BoundsPen(G);G['H'].draw(cap);ch=cap.bounds[3];adv=0;P=[]
    for z in t:P.append((C[ord(z)],adv));adv+=G[C[ord(z)]].width+sp
    adv-=sp;sy=(h or 10)/ch;sx=w/adv if w else sy;o=SVGPathPen(G,lambda v:('%.1f'%v).rstrip('0').rstrip('.'))
    for g,a in P:G[g].draw(TransformPen(o,(sx,0,0,-sy,x+a*sx,y)))
    return f'<path fill="{c}" d="{o.getCommands()}"/>'
R=lambda x,y,w,h,c:f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
K=lambda x,y,r,c,e='':f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"{e}/>'
P=lambda d,c,e='':f'<path d="{d}" fill="{c}"{e}/>'
def hatch(i,c,a=0,s=4,w=1.2):return f'<pattern id="{i}" width="{s}" height="{s}" patternUnits="userSpaceOnUse" patternTransform="rotate({a})"><path d="M0 {w/2}H{s}" stroke="{c}" stroke-width="{w}"/></pattern>'
def figur(x,y,s,c):  # winzige verhüllte Gestalt als Maßstab
    return P(f'M{x} {y}l{-1.7*s} 0l{.5*s} {-4.6*s}q{.1*s} {-1.7*s} {1.2*s} {-1.8*s}q{1.1*s} {.1*s} {1.2*s} {1.8*s}l{.5*s} {4.6*s}z',c)
def grate(seed,c,y0,y1,n,x0=0,x1=200):  # Windrippel im Sand
    r=random.Random(seed);d=''
    for i in range(n):
        y=y0+(y1-y0)*(i/n)**1.35;x=x0+r.random()*50
        while x<x1:
            l=18+r.random()*46;d+=f'M{x:.0f} {y:.1f}q{l/2:.0f} {-1.5-r.random()*2:.1f} {l:.0f} 0';x+=l+8+r.random()*26
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width=".9"/>'
S={}
# --- Trilogie: ein Panorama, Horizont und Dünenkämme laufen von Plakat zu Plakat weiter ---
def kamm(k,dx,y,licht,schatten):  # Kamm mit scharfer Licht- und Schattenseite; Endpunkte passen aneinander
    return licht and P(f'M0 {y}{k}L200 300L0 300Z',licht)
def eins():
    a,b,s,k,p='#f0a63a','#c9531a','#7a2a10','#120b07','#f4e3c3'
    o='<defs>'+hatch('h',b,0,5,1.6)+hatch('v',k,90,3,.7)+'</defs>'+R(0,0,200,300,a)+K(128,96,74,p)+f'<path d="M54 96h148v74H54z" fill="url(#h)" clip-path="url(#c)"/><clipPath id="c"><circle cx="128" cy="96" r="74"/></clipPath>'
    # Monolith: drei Betonscheiben mit Schlitz
    o+=P('M58 190V34l34-12v168z',k)+P('M92 190V22l16 9v159z',s)+P('M116 190V62l26-8v136z',k)+P('M142 190V54l12 7v129z',s)+R(66,58,3,96,a)+R(74,58,3,96,a)+R(122,82,14,3,a)+R(122,90,14,3,a)
    o+=P('M0 172Q46 150 96 166T200 160V300H0Z',b)+P('M96 166Q150 183 200 160V300H60Q128 232 96 166Z',s)+P('M0 206Q70 182 128 210T200 204V300H0Z',p)+P('M128 210Q166 226 200 204V300H92Q150 256 128 210Z',a)+grate(3,b,214,240,7,0,120)
    o+=figur(112,204,2.1,k)+P('M112 204l46 12l-47-9z',k,' opacity=".55"')
    o+=R(0,236,200,64,k)+text('DUNE',9,292,182,47,p)
    return o
def zwei():
    a,b,k,p='#d9260f','#7c0f08','#0d0706','#f4e3c3'
    o='<defs>'+hatch('h',k,0,4,1.1)+hatch('w',b,90,4,1.4)+'</defs>'+R(0,0,200,300,a)
    # Zwei Bauten, die sich fast berühren, dazwischen ein Spalt Licht
    o+=P('M98 0h6v204h-6z',p)+P('M0 0H98V204H0z',b)+P('M104 0H200V204H104z',k)
    o+=''.join(R(0,y,98-i*9,9,a) for i,y in enumerate(range(14,176,20)))+''.join(R(104+i*9,y,96-i*9,9,a) for i,y in enumerate(range(24,186,20)))
    o+=P('M98 0L52 204H98z','url(#h)')+K(101,70,23,p)+P('M101 47a23 23 0 0 1 0 46z',a)
    o+=P('M0 204Q50 178 104 196T200 212V300H0Z',p)+P('M104 196Q154 206 200 212V300H70Q140 250 104 196Z',a)+P('M101 197L84 240H118z',p)+grate(8,b,204,238,8,0,96)
    o+=figur(95,206,2,k)+figur(107,206,2,k)+P('M95 206l-13 34h7zM107 206l13 34h-7z',k,' opacity=".6"')
    o+=R(0,236,200,64,k)+text('DUNE',9,266,182,23,p)+text('PART TWO',9,293,182,20,a)
    return o
def drei():
    a,b,k,p,g='#e8862a','#24404f','#080b0e','#f1e6cf','#8fb7c4'
    o='<defs>'+hatch('h',g,0,3.4,.7)+hatch('v',a,90,3,.8)+'</defs>'+R(0,0,200,300,b)+R(0,0,200,190,'url(#h)')
    # Finsternis mit drei Ringen
    o+=K(100,84,80,k)+K(100,84,71,a)+K(100,84,62,k)+K(100,84,54,p)+K(107,80,49,k)
    # Stufenbau, der bis in die Finsternis ragt
    T=[(100,64,8),(100,84,22),(100,106,38),(100,130,56),(100,156,78)]
    for i,(x,y,w) in enumerate(T):
        n=T[i+1][1] if i+1<5 else 200;o+=R(x-w,y,w*2,n-y,p)+R(x,y,w,n-y,a)+R(x-w,y,w*2,3,k)
    o+=P('M96 64h8l12 136H84z',k)+''.join(R(96-i*.95,68+i*11,8+i*1.9,2.4,p) for i in range(12))
    o+=P('M0 188Q40 168 90 186T200 172V300H0Z',k)+P('M90 186Q150 206 200 172V300H70Q120 246 90 186Z','#1b1009')+P('M0 212Q60 192 118 212T200 206V300H0Z',a)+P('M118 212Q162 226 200 206V300H96Q140 256 118 212Z','#8f3f12')+grate(5,k,216,238,6,0,112)
    o+=figur(100,209,2.1,k)
    o+=R(0,236,200,64,k)+text('DUNE',9,266,182,23,p)+text('PART THREE',9,293,182,20,a)
    return o
def lynch():
    a,k,p,b='#f2b705','#1a0f22','#f6e7c6','#6b2a6f'
    o='<defs>'+hatch('h',k,0,4,1.5)+'</defs>'+R(0,0,200,300,k)+''.join(K(100,206,r,c) for r,c in zip(range(196,40,-22),[b,k,a,k,p,k,a,b]))
    o+=R(0,206,200,94,a)+P('M0 206h200v8H0z',k)
    o+=P('M100 40l9 118h26v48H65v-48h26z',k)+P('M100 40l9 118h26v48h-35z',b)+''.join(R(71+i*9,168,4,30,a) for i in range(7))
    for i in range(6):o+=R(0,218+i*4.2,200,.8+i*.35,k)
    o+=R(0,240,200,60,k)+text('DUNE',9,290,128,40,a)+text('1984',143,290,48,40,p)
    return o
def jodo():
    k,p='#101010','#f3ead6';L=['#ff3b1f','#ffb000','#ffe45c','#00a37a','#2f55ff','#a13bd6','#ff6fae']
    o=R(0,0,200,300,p);
    # Storyboard: neun Felder, das letzte blieb leer
    def feld(i,x,y):
        c=L[i%7];d=L[(i+3)%7];q=f'<svg x="{x}" y="{y}" width="56" height="56" viewBox="0 0 56 56">'+R(0,0,56,56,c)
        q+=[K(28,34,20,d)+K(28,34,12,k)+K(28,34,5,p),''.join(P(f'M28 56L{j*9-4} 0h5z',d) for j in range(8)),P('M0 40Q16 22 30 38T56 32V56H0z',k)+K(40,16,9,d),''.join(R(6+j*7,46-j*6,6,60,k if j%2 else d) for j in range(7)),K(28,28,24,k)+K(28,28,17,c)+K(28,28,10,d),P('M28 4L52 52H4z',d)+P('M28 4L28 52H4z',k),''.join(K(28,56,46-j*9,[k,d,c][j%3]) for j in range(5)),P('M6 56V20l14-12 14 12v36zM38 56V30h12v26z',k)+R(17,30,6,26,d)][i]
        return q+'</svg>'+f'<rect x="{x}" y="{y}" width="56" height="56" fill="none" stroke="{k}" stroke-width="3"/>'
    for i in range(9):
        x=9+i%3*63;y=9+i//3*63
        o+=feld(i,x,y) if i<8 else f'<rect x="{x}" y="{y}" width="56" height="56" fill="{p}" stroke="{k}" stroke-width="3" stroke-dasharray="7 5"/>'+P(f'M{x+12} {y+44}l4-11 22-22 7 7-22 22z',k)
    o+=R(0,200,200,100,k)+text("JODOROWSKY'S",9,235,182,25,L[1])+text('DUNE',9,290,182,46,p)
    return o
S={'dune|2021':eins(),'dune: part two|2024':zwei(),'dune: part three|2026':drei(),'dune|1984':lynch(),"jodorowsky's dune|2013":jodo()}
print('/* Eigene Plakate, erzeugt mit tools/plakate.py. Selbst gezeichnet, ohne Vorlagen aus echten Plakaten. */\nconst PLAK='+json.dumps(S,separators=(',',':'))+';')
