import html,sys,pathlib
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
B=pathlib.Path(__file__).parent; F=B/'f3'; D=B/'des'
# name -> (family, weight, out, xscale)
J={'index':[('yuji-boku',400,'sumo',.86),('zen-kaku-gothic-new',500,'t5',1),('zen-kaku-gothic-new',700,'t7',1)],
   'p1':[('yuji-boku',400,'sumo',.88),('biz-udpmincho',400,'t4',1),('biz-udpmincho',700,'t7',1)],
   'p2':[('yuji-boku',400,'sumo',.8),('zen-kaku-gothic-new',500,'t5',1),('zen-kaku-gothic-new',700,'t7',1)],
   'p3':[('yuji-boku',400,'sumo',.86),('biz-udpgothic',400,'t4',1),('biz-udpgothic',700,'t7',1)]}
for k in sys.argv[1:]:
    ch=set(html.unescape((D/f'{k}.html').read_text(encoding='utf-8')))|set('0123456789,.-〜、。「」ー')
    for fam,w,n,sx in J[k]:
        src=F/fam/'package/files'/f'{fam}-japanese-{w}-normal.woff2'
        o=subset.Options(flavor='woff2',layout_features=['palt','vert','vrt2','kern'])
        f=subset.load_font(str(src),o);s=subset.Subsetter(o);s.populate(unicodes=[ord(c) for c in ch]);s.subset(f)
        if sx!=1:
            gs=f.getGlyphSet();new={}
            for g in f.getGlyphOrder():
                rec=DecomposingRecordingPen(gs);gs[g].draw(rec)
                tp=TTGlyphPen(None);rec.replay(TransformPen(tp,(sx,0,0,1,0,0)));new[g]=tp.glyph()
            if 'glyf' in f:
                for g in new:
                    f['glyf'][g]=new[g];new[g].recalcBounds(f['glyf'])
                for g,(a,l) in list(f['hmtx'].metrics.items()):f['hmtx'][g]=(round(a*sx),round(l*sx))
        out=D/'f'/f'{dict(index="ix").get(k,k)}-{n}.woff2';subset.save_font(f,str(out),o)
        cm=f.getBestCmap();print(out.name,out.stat().st_size,'glyf' in f,'missing',''.join(sorted(c for c in ch if ord(c) not in cm and not c.isspace()))[:40])

# 'ix'
