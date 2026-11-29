"""Build the referee manuscript and exact-data figures from audited outputs.

No model inference, electronic-structure calculation, or network call occurs.
Dependencies: matplotlib, numpy, reportlab, svglib, Pillow, pypdf.
"""
from pathlib import Path
import argparse
import io
import json
import re
from html.parser import HTMLParser
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader, PdfWriter
from types import SimpleNamespace
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak, Preformatted
from svglib.svglib import svg2rlg

BASE = Path(__file__).resolve().parent
INK = '#182f43'
BLUE = '#326b91'
ORANGE = '#b55f30'
TEAL = '#2c7771'
GRAY = '#6b7784'
WIDTH = 504


def read_json(path):
    return json.loads(path.read_text())


def save_figure(fig, path):
    fig.savefig(path.with_suffix('.svg'), bbox_inches='tight')
    fig.savefig(path.with_suffix('.pdf'), bbox_inches='tight')
    fig.savefig(path.with_suffix('.png'), dpi=180, bbox_inches='tight')
    plt.close(fig)


def make_figures(q, c, terminal, guarded, out):
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.labelcolor':INK,'text.color':INK,
                         'axes.titleweight':'bold','svg.fonttype':'path'})
    anchor=next(a for a in q['anchor_rows'] if a['panel_id']=='H2O2_sto3g' and a['original_anchor'])
    points=sorted(anchor['rows']+[{'target_coordinate':90,'reference_difference':0,
             'method_differences':dict(PBE=0,PBE0=0,B3LYP=0)}], key=lambda x:x['target_coordinate'])
    xx=[p['target_coordinate'] for p in points]
    fig, axes=plt.subplots(1,2,figsize=(8.4,3.3),gridspec_kw={'width_ratios':[1.65,1]},constrained_layout=True)
    ax=axes[0]
    ax.plot(xx,[p['reference_difference'] for p in points],'-o',c=INK,lw=2,ms=3,label='FCI')
    for m,col in [('PBE',ORANGE),('PBE0',BLUE),('B3LYP',TEAL)]:
        ax.plot(xx,[p['method_differences'][m] for p in points],'-',c=col,lw=1.3,label=m)
    ax.set(xlabel='Fixed peroxide torsion (degrees)',ylabel='Energy relative to 90° (kcal/mol)',title='A  Original fixed-anchor comparison')
    ax.legend(frameon=False,ncol=2,fontsize=8)
    h=q['original_peroxide_headline']; ax=axes[1]
    vals=[h['reference_difference']]+[h['method_differences'][m] for m in ['PBE','PBE0','B3LYP']]
    labels=['FCI','PBE','PBE0','B3LYP']; cols=[INK,ORANGE,BLUE,TEAL]
    ax.scatter(vals,range(4),color=cols,s=45,zorder=4)
    ax.axvspan(h['envelope_low'],h['envelope_high'],color=BLUE,alpha=.12)
    ax.set(yticks=range(4),yticklabels=labels,xlabel='0° minus 90° (kcal/mol)',title='B  Shared discrepancy')
    ax.invert_yaxis(); ax.set_xlim(7.65,8.75)
    ax.text(.03,.06,'DFT span: 0.14256\nNearest FCI error: 0.61755',transform=ax.transAxes,fontsize=8)
    save_figure(fig,out/'figure1_peroxide')

    fig, axes=plt.subplots(1,2,figsize=(8.4,3.5),constrained_layout=True)
    coords=list(range(0,181,15)); matrix=np.full((13,13),np.nan)
    for p in q['unordered_pair_rows']:
        if p['panel_id']!='H2O2_sto3g': continue
        a=coords.index(p['a_coordinate']);b=coords.index(p['b_coordinate'])
        matrix[a,b]=matrix[b,a]=p['nearest_envelope_error']
    masked=np.ma.masked_invalid(matrix)
    im=axes[0].imshow(masked,origin='lower',cmap='magma_r',vmin=0,vmax=.70)
    axes[0].set(xticks=range(0,13,2),xticklabels=coords[::2],yticks=range(0,13,2),yticklabels=coords[::2],
                xlabel='Second geometry (degrees)',ylabel='First geometry (degrees)',title='A  Peroxide pairwise envelope miss')
    fig.colorbar(im,ax=axes[0],label='Distance outside DFT envelope (kcal/mol)',shrink=.85)
    ps=q['panel_summary']; names=['H₂/STO-3G','H₂/cc-pVDZ','H₄/STO-3G','H₂O₂/STO-3G']
    total=[p['unordered_pairs'] for p in ps]; inside=[p['unordered_pair_coverage'] for p in ps]
    axes[1].barh(range(4),total,color='#eadbd2',label='Outside')
    axes[1].barh(range(4),inside,color=BLUE,label='Inside')
    axes[1].set(yticks=range(4),yticklabels=names,xlabel='Distinct unordered geometry pairs',title='B  Reference inclusion')
    axes[1].invert_yaxis();axes[1].set_xlim(0,90)
    for i,(n,t) in enumerate(zip(inside,total)): axes[1].text(t+1,i,f'{n}/{t}',va='center',fontsize=8)
    axes[1].legend(frameon=False,loc='upper right',fontsize=8)
    save_figure(fig,out/'figure2_pairs')

    fig,axes=plt.subplots(1,2,figsize=(8.4,3.4),constrained_layout=True)
    selected=['M3GNet_top1','CHGNet_window','MACE_window','M3GNet_window','union_window','difference_graph','full']
    labels=['M3GNet top 1','CHGNet window','MACE window','M3GNet window','Three-model union','Difference graph','Retain all']
    rows=c['oxide']['summary']['all']
    for ax,key,xlab in [(axes[0],'retained','Retained inputs (of 367)'),(axes[1],'complete_retention_pools','Complete-retention pools (of 103)')]:
        vals=[rows[p][key] for p in selected]
        ax.barh(range(len(vals)),vals,color=[GRAY,BLUE,BLUE,BLUE,TEAL,ORANGE,INK])
        ax.set(yticks=range(len(vals)),yticklabels=labels if ax is axes[0] else ['']*len(vals),xlabel=xlab)
        ax.invert_yaxis();ax.set_xlim(0,max(vals)*1.12)
        for i,v in enumerate(vals): ax.text(v+max(vals)*.015,i,str(v),va='center',fontsize=8)
    axes[0].set_title('A  Workload proxy');axes[1].set_title('B  Scientific decision')
    save_figure(fig,out/'figure3_oxide')

    fig,axes=plt.subplots(1,2,figsize=(8.4,3.3),constrained_layout=True)
    choices=[('boundary',ORANGE,'Boundary score'),('cheap_top',BLUE,'Predicted-energy order'),('union_cost',TEAL,'One-step total-cost score')]
    for ax,name,title in zip(axes,['bounded_offset','bounded_curvature'],['A  Valid offset bounds','B  Valid curvature bounds']):
        rows=next(s['rows'] for s in terminal['scenarios'] if s['scenario']==name)
        for pol,col,label in choices:
            vals=[r for r in rows if r['policy']==pol]
            ax.plot([r['budget'] for r in vals],[r['mean_terminal_total_unique_work'] for r in vals],'-o',color=col,lw=1.7,ms=3,label=label)
        ax.set(xlabel='Maximum acquisition budget',ylabel='Mean total unique reference lookups',title=title,xticks=[0,1,2,4,8])
        ax.grid(axis='y',alpha=.15)
    axes[0].legend(frameon=False,fontsize=7.5)
    save_figure(fig,out/'figure4_cost')

    fig,axes=plt.subplots(1,2,figsize=(8.4,3.1),constrained_layout=True)
    labs=['No acquisition','Boundary','Energy order','Total-cost score']
    rows=next(s['rows'] for s in terminal['scenarios'] if s['scenario']=='misspecified_offset')
    rr=[next(r for r in rows if r['policy']==pol and r['budget']==b) for pol,b in [('cheap_top',0),('boundary',4),('cheap_top',4),('union_cost',4)]]
    x=np.arange(4);width=.36
    axes[0].bar(x-width/2,[r['preterminal_full_retention_count'] for r in rr],width,color=GRAY,label='At screening stop')
    axes[0].bar(x+width/2,[r['terminal_full_retention_count'] for r in rr],width,color=BLUE,label='After verification/fallback')
    axes[1].bar(x-width/2,[r['mean_preterminal_work_count'] for r in rr],width,color=GRAY,label='Shortlist cost projection')
    axes[1].bar(x+width/2,[r['mean_terminal_total_unique_work'] for r in rr],width,color=BLUE,label='Complete workflow')
    for ax in axes: ax.set_xticks(x,labs,rotation=15,ha='right');ax.spines[['top','right']].set_visible(False)
    axes[0].set(ylabel='Pools with complete retention (of 256)',ylim=(0,280),title='A  Retention after actual verification')
    axes[1].set(ylabel='Mean total unique reference lookups',ylim=(0,17.5),title='B  Cost of the rescue')
    axes[0].legend(frameon=False,fontsize=7.2,loc='upper left',bbox_to_anchor=(0,-.31))
    axes[1].legend(frameon=False,fontsize=7.2,loc='upper left',bbox_to_anchor=(0,-.31))
    save_figure(fig,out/'figure5_terminal')


def styles():
    fonts=Path('/usr/share/fonts/truetype/dejavu')
    for name,file in [('Body','DejaVuSerif.ttf'),('BodyB','DejaVuSerif-Bold.ttf'),('BodyI','DejaVuSerif-Italic.ttf'),
                      ('Sans','DejaVuSans.ttf'),('SansB','DejaVuSans-Bold.ttf'),('Mono','DejaVuSansMono.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    pdfmetrics.registerFontFamily('Body',normal='Body',bold='BodyB',italic='BodyI',boldItalic='BodyB')
    pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansB',italic='Sans',boldItalic='SansB')
    return {
        'body':ParagraphStyle('body',fontName='Body',fontSize=10.2,leading=13.8,textColor=colors.HexColor(INK),spaceAfter=6,allowWidows=0,allowOrphans=0),
        'h1':ParagraphStyle('h1',fontName='SansB',fontSize=14,leading=18,spaceBefore=15,spaceAfter=8,textColor=colors.HexColor(INK),keepWithNext=True),
        'h2':ParagraphStyle('h2',fontName='SansB',fontSize=11,leading=15,spaceBefore=11,spaceAfter=5,textColor=colors.HexColor(INK),keepWithNext=True),
        'caption':ParagraphStyle('caption',fontName='Body',fontSize=8.6,leading=11.8,spaceBefore=5,spaceAfter=11,textColor=colors.HexColor(INK)),
        'small':ParagraphStyle('small',fontName='Body',fontSize=8.7,leading=11.8,spaceAfter=5,textColor=colors.HexColor(INK)),
        'cell':ParagraphStyle('cell',fontName='Sans',fontSize=8.2,leading=11,textColor=colors.HexColor(INK)),
        'headcell':ParagraphStyle('headcell',fontName='SansB',fontSize=8.2,leading=11,textColor=colors.white),
        'title':ParagraphStyle('title',fontName='BodyB',fontSize=23,leading=28,spaceAfter=10,textColor=colors.HexColor(INK)),
        'subtitle':ParagraphStyle('subtitle',fontName='Body',fontSize=13,leading=18,spaceAfter=14,textColor=colors.HexColor(INK)),
        'authors':ParagraphStyle('authors',fontName='Sans',fontSize=10,leading=14,spaceAfter=15,textColor=colors.HexColor(INK)),
        'code':ParagraphStyle('code',fontName='Mono',fontSize=7.7,leading=10.7,spaceBefore=5,spaceAfter=8),
    }


def scaled_svg(path,width=WIDTH,maxheight=None):
    drawing=svg2rlg(str(path))
    factor=width/drawing.width
    if maxheight is not None: factor=min(factor,maxheight/drawing.height)
    drawing.scale(factor,factor); drawing.width*=factor;drawing.height*=factor
    drawing.hAlign='CENTER'
    return drawing


def make_pdf(blocks,output,figures):
    st=styles();story=[];eqn=0
    for block_index,b in enumerate(blocks):
        kind=b['type']
        if kind in ['paragraph','small','title','subtitle','authors']:
            paragraph=Paragraph(b['text'],st['body' if kind=='paragraph' else kind])
            if block_index+1<len(blocks) and blocks[block_index+1]['type']=='equation':
                paragraph.keepWithNext=True
            story.append(paragraph)
        elif kind=='heading': story.append(Paragraph(b['text'],st['h1' if b.get('level',1)==1 else 'h2']))
        elif kind=='equation':
            eqn+=1;buf=io.BytesIO()
            render_math=b['math'].replace(r'\bigl',r'\left').replace(r'\bigr',r'\right')
            math_to_image('$'+render_math+'$',buf,format='svg',dpi=160,color=INK,
                          prop=FontProperties(family='DejaVu Sans',size=12))
            path=figures/f'equation{eqn}.svg';path.write_bytes(buf.getvalue())
            d=svg2rlg(str(path))
            factor=min(1.0,WIDTH/d.width,b.get('maxheight',36)/d.height)
            d.scale(factor,factor);d.width*=factor;d.height*=factor;d.hAlign='CENTER'
            gap=Spacer(1,5);gap.keepWithNext=True
            story.extend([gap,d,Spacer(1,8)])
        elif kind=='figure':
            d=scaled_svg(figures/(b['name']+'.svg'),WIDTH)
            story.append(KeepTogether([d,Paragraph(b['caption'],st['caption'])]))
        elif kind=='table':
            data=[]
            for i,row in enumerate(b['rows']):
                data.append([Paragraph(str(v),st['headcell' if i==0 else 'cell']) for v in row])
            widths=[WIDTH*x/sum(b['widths']) for x in b['widths']]
            t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(INK)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
                                  ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
                                  ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),
                                  ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f5f7')]),
                                  ('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#b5c2cb'))]))
            caption=Paragraph(b['caption'],st['caption']);caption.keepWithNext=True
            story.append(caption)
            story.append(t);story.append(Spacer(1,10))
        elif kind=='code': story.append(Preformatted(b['text'],st['code'],maxLineLength=89))
        elif kind=='pagebreak':story.append(PageBreak())
        else:raise ValueError(kind)
    def page(canvas,doc):
        canvas.setTitle('When agreement cannot certify an energy decision')
        canvas.setAuthor('Hasan Laith; Ahmad Alsheikh')
        canvas.setSubject('Erkidu working manuscript: adversarial audit of competitive-set retention and reference cost')
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#bfc9d0'));canvas.setLineWidth(.4)
        if doc.page>1:
            canvas.setFont('Sans',7.4);canvas.setFillColor(colors.HexColor(GRAY))
            canvas.drawString(54,760,'ERKIDU  |  COMPETITIVE-SET RETENTION AND REFERENCE COST')
            canvas.line(54,751,558,751)
        canvas.setFont('Sans',7.5);canvas.setFillColor(colors.HexColor(GRAY))
        canvas.drawString(54,31,'Working manuscript for author review  ·  29 November 2026')
        canvas.drawRightString(558,31,str(doc.page));canvas.restoreState()
    doc=SimpleDocTemplate(str(output),pagesize=letter,rightMargin=54,leftMargin=54,topMargin=53,bottomMargin=51,
                          title='When agreement cannot certify an energy decision',author='Hasan Laith; Ahmad Alsheikh')
    doc.build(story)
    # Stamp running matter last so vector-figure backgrounds cannot obscure it.
    reader=PdfReader(output);writer=PdfWriter()
    for index,content_page in enumerate(reader.pages,1):
        overlay=io.BytesIO();canvas=Canvas(overlay,pagesize=letter)
        page(canvas,SimpleNamespace(page=index));canvas.save();overlay.seek(0)
        content_page.merge_page(PdfReader(overlay).pages[0]);writer.add_page(content_page)
    writer.add_metadata({'/Title':'When agreement cannot certify an energy decision',
                         '/Author':'Hasan Laith; Ahmad Alsheikh',
                         '/Subject':'Erkidu working manuscript: adversarial audit of competitive-set retention and reference cost',
                         '/Creator':'ReportLab manuscript builder', '/Producer':'ReportLab and pypdf'})
    with output.open('wb') as stream:writer.write(stream)


def latex_from_blocks(blocks,output):
    """Provide editable TeX alongside the canonical ReportLab source/JSON."""
    def escaped(s):
        replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','_':r'\_','#':r'\#',
                      '{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
        return ''.join(replacements.get(char,char) for char in s)
    def plain(s):
        class Inline(HTMLParser):
            def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
            def handle_data(self,data):self.parts.append(escaped(data))
            def handle_starttag(self,tag,attrs):
                if tag=='br':self.parts.append(' ')
                elif tag in ('b','i','super','sub'):
                    self.parts.append({'b':r'\textbf{','i':r'\textit{','super':r'\textsuperscript{','sub':r'\textsubscript{'}[tag])
                elif tag=='link':self.parts.append(r'\href{'+dict(attrs)['href']+'}{')
            def handle_endtag(self,tag):
                if tag in ('b','i','super','sub','link'):self.parts.append('}')
        parser=Inline();parser.feed(s);return ''.join(parser.parts)
    out=[r'\documentclass[11pt]{article}',r'\usepackage[margin=0.85in]{geometry}',r'\usepackage{fontspec,amsmath,amssymb,graphicx,longtable,booktabs,hyperref}',
         r'\usepackage{caption}',r'\captionsetup{labelformat=empty}',r'\setmainfont{DejaVu Serif}',r'\setlength{\parindent}{0pt}',r'\setlength{\parskip}{6pt}',r'\begin{document}']
    for b in blocks:
        t=b['type']
        if t in ['title','subtitle','authors']:out.append(r'{\large '+plain(b['text'])+r'}\par')
        elif t in ['paragraph','small']:out.append(plain(b['text'])+'\n')
        elif t=='heading':out.append(('\\section*{' if b.get('level',1)==1 else '\\subsection*{')+plain(b['text'])+'}')
        elif t=='equation':out.append('\\[ '+b['math']+' \\]')
        elif t=='figure':out.append(r'\begin{figure}[ht]\centering\includegraphics[width=\linewidth]{figures/'+b['name']+r'.pdf}\caption{'+plain(b['caption'])+r'}\end{figure}')
        elif t=='table':
            # Account for both sides of every column's tabular padding.
            usable=1-(12*len(b['widths'])/491.0)
            widths=[usable*x/sum(b['widths']) for x in b['widths']]
            out.append('\\begin{longtable}{'+''.join('p{'+str(round(w,3))+'\\linewidth}' for w in widths)+'}')
            out.append('\\caption{'+plain(b['caption'])+'}\\\\\\toprule')
            for i,row in enumerate(b['rows']):
                out.append(' & '.join(plain(str(v)) for v in row)+r'\\')
                if i==0:out.append(r'\midrule\endhead')
            out.append(r'\bottomrule\end{longtable}')
        elif t=='code':out.append('\\begin{verbatim}\n'+b['text']+'\n\\end{verbatim}')
        elif t=='pagebreak':out.append(r'\clearpage')
    out.append(r'\end{document}')
    output.write_text('\n'.join(out)+'\n')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--outdir',type=Path,default=BASE/'paper')
    a=parser.parse_args();a.outdir.mkdir(exist_ok=True,parents=True)
    q=read_json(BASE/'quantum/quantum_audit_results.json')
    c=read_json(BASE/'outputs/competitive_audit.json')
    t=read_json(BASE/'synthetic/terminal_summary.json')
    g=read_json(BASE/'synthetic/guarded_summary.json')
    figs=a.outdir/'figures';make_figures(q,c,t,g,figs)
    from manuscript_content import build_blocks
    blocks=build_blocks(q,c,t,g)
    (a.outdir/'manuscript_content.json').write_text(json.dumps(blocks,indent=2,ensure_ascii=False)+'\n')
    make_pdf(blocks,a.outdir/'Erkidu_Adversarial_Research_Paper.pdf',figs)
    latex_from_blocks(blocks,a.outdir/'Erkidu_Adversarial_Research_Paper.tex')
    from pypdf import PdfReader
    pages=len(PdfReader(str(a.outdir/'Erkidu_Adversarial_Research_Paper.pdf')).pages)
    print(json.dumps({'pages':pages,'blocks':len(blocks),'pdf':str(a.outdir/'Erkidu_Adversarial_Research_Paper.pdf')}))


if __name__=='__main__':main()
