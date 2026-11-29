#!/usr/bin/env python3
"""Build the executed-study report from recorded results, never embedded fixtures."""
from __future__ import annotations

from collections import Counter
from html import escape
import json
import re
import shutil
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / 'output/pdf'
FIG = HERE / 'figures'
PUBLIC = ROOT / ('dist' if (ROOT / 'dist').exists() else 'blindspot')
BASE = ROOT / 'research/basis_stress_2026_11_29'
CERT = ROOT / 'research/hamiltonian_certificates_2026_11_29'
KCAL = 627.5094740631
INK = '#1e303b'
TEAL = '#236b72'
COLORS = {'FCI':'#141b20', 'CCSD(T)':'#18232c', 'CCSD':'#77638e', 'RHF':'#909da6', 'PBE':'#4a7995', 'PBE0':'#28766a', 'B3LYP':'#b16b44'}
METHODS = ('PBE', 'PBE0', 'B3LYP')


def load(path):
    return json.loads(path.read_text())


def f(x, digits=3):
    return 'Unavailable' if x is None else f'{x:,.{digits}f}'


def angles(xs):
    return ', '.join(f'{x:g}' for x in xs) + ' degrees'


def savefig(fig, name):
    fig.savefig(FIG / f'{name}.png', dpi=200, bbox_inches='tight', facecolor='white')
    fig.savefig(FIG / f'{name}.svg', bbox_inches='tight', facecolor='white')
    plt.close(fig)
    return FIG / f'{name}.png'


def figures(basis, cert, integer):
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':9, 'axes.spines.top':False,
                         'axes.spines.right':False, 'axes.labelcolor':INK, 'text.color':INK,
                         'xtick.color':INK, 'ytick.color':INK, 'axes.edgecolor':'#c6d0d5'})
    selected = [next(c for c in basis['curves'] if c['basis']==b and c['reference_method']==r)
                for b,r in [('sto-3g','FCI'), ('cc-pvdz','CCSD(T)'), ('cc-pvtz','CCSD(T)')]]
    fig, axs = plt.subplots(3, 1, figsize=(6.9, 7.7), sharex=True, constrained_layout=True)
    for ax, curve in zip(axs, selected):
        pts=curve['points']; xs=[p['angle_deg'] for p in pts]
        ax.plot(xs, [p['reference_relative_kcal_mol'] for p in pts], 'o-', ms=3.5, lw=2,
                color=COLORS[curve['reference_method']], label=curve['reference_method'])
        for method in METHODS:
            valid=[p for p in pts if method in p['methods']]
            ax.plot([p['angle_deg'] for p in valid], [p['methods'][method]['relative_kcal_mol'] for p in valid],
                    '.-', lw=1.1, ms=4, color=COLORS[method], label=method)
        ax.axhline(0, color='#cbd4d8', lw=.65)
        ax.axvline(90, color='#cbd4d8', lw=.65, ls=':')
        ax.set_title(f"{curve['basis']} | comparator: {curve['reference_method']}", loc='left', fontsize=10)
        ax.set_ylabel('E - E(90°)\n(kcal/mol)')
        ax.grid(axis='y', alpha=.15)
    axs[0].legend(ncol=4, frameon=False, loc='upper right', fontsize=8)
    axs[-1].set_xlabel('Fixed H-O-O-H torsion (degrees)')
    axs[-1].set_xticks(range(0,181,30))
    paths={'basis':savefig(fig,'basis_curves')}

    policies=[p for p in basis['policies'] if p['reference_basis']=='cc-pvtz' and
              p['reference_method']=='CCSD(T)' and p['delta_kcal_mol']==.5 and
              p['policy'] in ['PBE0 top 1','PBE0 top 2','PBE0 delta window','Union of three delta windows','Unanimous dominance','Retain all']]
    fig, ax=plt.subplots(figsize=(6.9,6.3),constrained_layout=True)
    y=0; labels=[]; yticks=[]
    for b in ['sto-3g','cc-pvdz','cc-pvtz']:
        for p in [p for p in policies if p['source_basis']==b]:
            for a in p['angles_deg']:
                retained=a in p['retained_angles_deg']; competitive=a in p['competitive_angles_deg']
                color='#b35241' if competitive and not retained else TEAL if retained else '#dce3e6'
                ax.scatter(a,y,s=55,marker='s',c=color,edgecolors=INK if competitive else 'none',linewidths=1)
            labels.append(f"{b} | {p['policy']}");yticks.append(y);y+=1
        y+=.6
    ax.set_yticks(yticks,labels,fontsize=7.3);ax.invert_yaxis();ax.set_xticks(range(0,181,30))
    ax.set_xlabel('Common sampled torsion (degrees)')
    ax.set_title('Screening against cc-pVTZ CCSD(T), tolerance 0.5 kcal/mol',loc='left',fontsize=10)
    paths['retention']=savefig(fig,'retention_comparison')

    primary=next(p for p in cert['policies'] if p['mode']=='paired_incumbent' and p['delta_hartree']==.001)
    fig, ax=plt.subplots(figsize=(6.9,3.6),constrained_layout=True)
    cases=cert['cases']; threshold=primary['threshold']['approximate']
    xs=[c['geometry']['coordinate_value'] for c in cases]
    es=[c['reference']['dense_ground_energy_hartree'] for c in cases]
    retained=[c['geometry']['geometry_id'] in primary['retained_geometry_ids'] for c in cases]
    ax.plot(xs,es,color='#aebbc2',lw=1)
    ax.scatter([x for x,r in zip(xs,retained) if r],[e for e,r in zip(es,retained) if r],s=55,c=TEAL,label='Retained; proof inconclusive')
    ax.scatter([x for x,r in zip(xs,retained) if not r],[e for e,r in zip(es,retained) if not r],s=55,marker='x',c='#8c4f3f',label='Excluded by exact proof')
    ax.axhline(threshold,color='#596b77',ls='--',lw=1,label='Incumbent upper bound + tolerance')
    ax.set_xlabel('H4 rectangle width (Å); height fixed at 1.2 Å')
    ax.set_ylabel('Audited matrix ground energy (Hartree)')
    ax.legend(frameon=False,fontsize=8,loc='lower left');ax.grid(axis='y',alpha=.15)
    paths['certificate']=savefig(fig,'certified_exclusions')

    fig, ax=plt.subplots(figsize=(6.9,3.0),constrained_layout=True)
    a=primary['accounting']
    fast=next(p for p in integer['policies'] if p['mode']=='paired_incumbent')
    labels=['Full RHF + FCI reference','Exact rational proof pipeline','Integer-congruence amendment']
    values=[a['composed_full_fci_seconds'],a['composed_pipeline_seconds'],fast['accounting']['composed_pipeline_seconds']]
    ax.barh(labels,values,color=['#54788a','#9caeb8',TEAL],height=.5)
    ax.invert_yaxis();ax.set_xlabel('Recorded component-sum wall time (seconds)')
    for i,v in enumerate(values):ax.text(v+.15,i,f'{v:.3f} s',va='center',fontsize=9)
    ax.set_xlim(0,max(values)*1.23);ax.grid(axis='x',alpha=.15)
    paths['cost']=savefig(fig,'certificate_cost')
    return paths


def main():
    OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
    b=load(BASE/'analysis.json');c=load(CERT/'results/study_results.json')
    integer=load(CERT/'results_integer_congruence/summary.json')
    fast=next(p for p in integer['policies'] if p['mode']=='paired_incumbent')
    if not b['curves'] or not c['verification']['all_competitive_retained']:
        raise RuntimeError('A completed study with an auditable result is required')
    plots=figures(b,c,integer)
    primary=next(p for p in c['policies'] if p['mode']=='paired_incumbent' and p['delta_hartree']==.001)
    curves={(x['basis'],x['reference_method']):x for x in b['curves']}
    st=curves[('sto-3g','FCI')];bridge=curves[('sto-3g','CCSD(T)')]
    dz=curves[('cc-pvdz','CCSD(T)')];tz=curves[('cc-pvtz','CCSD(T)')]
    bridge_error=st['summary']['method_statistics']['CCSD(T)']['max_abs_relative_error_kcal_mol']
    new_records=[r for r in b['records'] if r['provenance']=='new_primary']
    pri_case_count=len({(r['basis'],r['angle_deg']) for r in new_records})
    full_roster=all(x['summary']['complete_declared_roster'] for x in [bridge,dz,tz])
    positive=[p for p in primary['certificates'] if p['certified']]

    fonts=Path('/usr/share/fonts/truetype/dejavu')
    for name,file in [('Body','DejaVuSerif.ttf'),('BodyBold','DejaVuSerif-Bold.ttf'),('Sans','DejaVuSans.ttf'),('SansBold','DejaVuSans-Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    pdfmetrics.registerFontFamily('Body',normal='Body',bold='BodyBold',italic='Body',boldItalic='BodyBold')
    pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansBold',italic='Sans',boldItalic='SansBold')
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle('Text',fontName='Body',fontSize=10,leading=14.2,spaceAfter=9,textColor=colors.HexColor(INK)))
    styles.add(ParagraphStyle('SmallText',parent=styles['Text'],fontSize=8.3,leading=11.5,spaceAfter=6))
    styles.add(ParagraphStyle('TitleX',fontName='Body',fontSize=25,leading=29,spaceAfter=14,textColor=colors.HexColor(INK)))
    styles.add(ParagraphStyle('H1X',fontName='SansBold',fontSize=15,leading=20,spaceBefore=4,spaceAfter=13,textColor=colors.HexColor(INK)))
    styles.add(ParagraphStyle('H2X',fontName='SansBold',fontSize=10.8,leading=15,spaceBefore=11,spaceAfter=7,textColor=colors.HexColor(TEAL)))
    styles.add(ParagraphStyle('LabelX',fontName='SansBold',fontSize=8.5,leading=12,spaceAfter=14,textColor=colors.HexColor(TEAL)))
    styles.add(ParagraphStyle('CaptionX',fontName='Sans',fontSize=8.4,leading=11.5,spaceAfter=12,textColor=colors.HexColor('#50626c')))
    story=[]; html_story=[]
    def html_markup(text):
        text=text.replace('<super>','<sup>').replace('</super>','</sup>')
        text=re.sub(r'<link href="([^"]+)" color="[^"]+">',r'<a href="\1">',text)
        return text.replace('</link>','</a>')
    def para(text,style='Text'):
        story.append(Paragraph(text,styles[style]))
        tag={'TitleX':'h1','H1X':'h2','H2X':'h3'}.get(style,'p')
        html_story.append(f'<{tag} class="{style}">{html_markup(text)}</{tag}>')
    def heading(text):para(text,'H1X')
    def sub(text):para(text,'H2X')
    def page():
        story.append(PageBreak())
        html_story.append('<hr>')
    def table(headers,rows,widths=None):
        data=[[Paragraph(escape(str(x)),styles['SmallText']) for x in row] for row in [headers,*rows]]
        t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9eff1')),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#8da3ad')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d6dfe3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        story.extend([t,Spacer(1,10)])
        html_story.append('<div class="table-scroll"><table><thead><tr>'+''.join('<th>'+escape(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>')
    def image(path,width=6.55*inch):
        from PIL import Image as PI
        with PI.open(path) as im:w,h=im.size
        story.append(Image(str(path),width=width,height=width*h/w))
        dest=PUBLIC/'decision-figures'/path.name;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest)
        html_story.append(f'<figure><img src="decision-figures/{path.name}" alt="{escape(path.stem.replace("_"," "))}"></figure>')
    def link(url,label):return f'<link href="{escape(url,quote=True)}" color="#236b72">{escape(label)}</link>'

    para('ERKIDU / EXECUTED RESEARCH / 29 NOVEMBER 2026','LabelX')
    para('Exact exclusion certificates and basis sensitivity in molecular screening','TitleX')
    para('Research report prepared for Hasan Laith and Ahmad Alsheikh','SmallText')
    sub('Abstract')
    para('A useful screening method must justify its exclusions for the intended energy model and reduce the cost of completing the scientific task. We examine these requirements separately using a controlled peroxide basis study and a direct Hamiltonian certificate on a ten-geometry H4 scan.')
    para(f'The peroxide follow-up records {len(new_records)} new primary method-energy entries across {pri_case_count} geometry-basis cases. The sampled correlated minimum occurs at {angles(st["summary"]["sampled_minimum_angles_deg"])} in STO-3G FCI, {angles(dz["summary"]["sampled_minimum_angles_deg"])} in cc-pVDZ CCSD(T), and {angles(tz["summary"]["sampled_minimum_angles_deg"])} in cc-pVTZ CCSD(T). Within STO-3G, the largest anchored CCSD(T)-FCI discrepancy is {f(bridge_error,6)} kcal/mol. The larger-basis coupled-cluster calculations remain approximate comparators.')
    para(f'For H4, exact positive-definiteness certificates exclude {primary["excluded_count"]} of ten explicitly defined finite matrices at a tolerance of 1 mEh. The retained set includes the audited minimum despite a different initial Hartree-Fock incumbent. A subsequent exact-integer congruence implementation reproduces those exclusions with {f(fast["accounting"]["fraction_policy_to_integer_policy_ratio"],1)} times less observed policy computation. Its composed workflow still costs {f(fast["accounting"]["composed_pipeline_seconds"])} s versus {f(fast["accounting"]["composed_full_fci_seconds"])} s for full RHF-FCI: {f(fast["accounting"]["pipeline_to_full_fci_ratio"],2)} times as much. Correct exclusions therefore do not establish acceleration.')
    para('The contribution is a reproducible controlled test, a direct exclusion implementation with independently checkable arithmetic, and complete accounting for its unfavorable cost on this workload. Exactness applies to the recorded rounded matrices. Neither their proof nor a larger orbital basis supplies an experimental or complete-basis chemical guarantee. No claim of discovering peroxide conformations, correlated functional errors, or positive-definiteness theory is made.','SmallText')
    table(['Question','Evidence supplied'],[['Does the target energy surface change?','Matched rigid geometries; three bases; CCSD(T)-FCI bridge.'],['Can an exclusion follow from checked premises?','Exact Rayleigh upper bound and positive-definiteness certificate.'],['Does the complete workflow save work?','Measured prerequisite, screening, verification and reference components.']], [2.0*inch,4.55*inch])

    page();heading('1. Scientific question and prior evidence')
    para('Let E_i be the target energy of candidate i, and let delta be the largest energy excess regarded as scientifically competitive. The task is to retain every input whose target energy is within delta of the minimum. Finding any acceptable input, retaining an exact minimum, and preserving the whole competitive set are different endpoints. All results below refer to recorded input geometries, not distinct relaxed basins, thermodynamic phases, or free-energy populations.')
    para('<b>S<sub>δ</sub>(E) = {i : E<sub>i</sub> ≤ min<sub>j</sub> E<sub>j</sub> + δ}.</b> A screen is safe for a specified energy vector when this competitive set is a subset of its retained inputs. A proof of safety requires valid premises about the target energies, not merely agreement between several approximations.')
    sub('Why the peroxide example required a harder test')
    para('The previous rigid STO-3G scan gave a narrow PBE/PBE0/B3LYP range for the 0-to-90-degree energy difference, while FCI lay outside that range. That establishes a discrepancy inside the chosen finite basis. It does not establish a reliable conformational ordering for a better description of the molecule. The archived FCI minimum at 180 degrees made basis and reference sensitivity a direct alternative explanation to investigate.')
    para('Peroxide basis sensitivity is longstanding prior art. Cremer explicitly studied the effects of polarization, correlation and geometry optimization, including minimal-basis descriptions that failed to produce the skew minimum [1]. Much later work used very large correlation-consistent bases and corrections beyond conventional coupled cluster to obtain an accurate peroxide surface [2]. The present fixed-coordinate scan is not a replacement for that molecular characterization.')
    sub('What agreement and numerical verification can establish')
    para('Shared functional error also has direct antecedents. The BEEF-vdW work discusses cases in which similar predictions from several functionals understate actual error [3]. A raw min-max envelope across three named functionals is not a confidence interval with a specified coverage probability. This report tests its numerical consequences rather than relabeling it as calibrated uncertainty.')
    para('Positive-definiteness verification is likewise established numerical analysis [4]. We use it as a decision primitive: determine whether a candidate Hamiltonian has any state below a threshold. The primitive can be mathematically correct while being slower than ordinary reference calculation. Numerical validity and cost are evaluated independently throughout.')

    page();heading('2. Controlled basis and reference experiment')
    para('The peroxide study preserves the original thirteen Cartesian geometries. The O-O distance is 1.45 angstrom, each O-H distance is 0.97 angstrom, and the H-O-O angles are 100 degrees. Torsions span 0 to 180 degrees in 15-degree steps. Coordinates are fixed; no geometry optimization, vibrational correction, solvation, finite-temperature correction, or experimental fitting is performed.')
    table(['Basis','New calculations','Comparator'],[['STO-3G','RHF, CCSD, CCSD(T)','Archived singlet FCI and three DFT curves'],['cc-pVDZ','RHF, CCSD, CCSD(T), PBE, PBE0, B3LYP','Same-basis CCSD(T)'],['cc-pVTZ','RHF, CCSD, CCSD(T), PBE, PBE0, B3LYP','Same-basis CCSD(T)']], [1.1*inch,2.95*inch,2.5*inch])
    para('The all-electron calculations use PySCF 2.15.1 and LibXC 7.1.2, four CPU threads, no frozen core, no effective core potential, no density fitting, and a nonrelativistic closed-shell specification. Two SCF initial guesses are attempted; the lower converged solution is selected. Internal and external stability are recorded, and documented retries retain their original attempts. Grid level 4 is primary; fixed grid-5 sensitivity points are recorded separately. Full numerical settings, code digests and attempts are preserved in the protocol and raw logs [5].')
    para('The protocol was hashed locally before the first new quantum calculation. All original STO-3G outcomes were already exposed. A cc-pVTZ calculation at the preselected 90-degree geometry measured feasibility and was repeated in the primary roster. Timing, not observed energies, selected the declared full or reduced roster. This is local computational precommitment on development geometries, not external preregistration or an independent chemistry test.')
    para(f'The executed cc-pVTZ roster is {angles(tz["angles_deg"])}. Complete declared rosters: {"yes" if full_roster else "at least one incomplete; inspect availability fields"}. Cross-basis screening uses only common executed angles. A different number of candidate geometries must not be mistaken for a basis effect.')
    sub('Two distinct energy transformations')
    para('Curve comparisons subtract each method\'s own energy at the same 90-degree anchor. Screening uses each method\'s own minimum over the common candidate roster. These operations answer different questions. Anchors are excluded from envelope-coverage counts because their relative energy is zero by construction.')

    page();heading('3. Executed relative-energy curves')
    image(plots['basis'],6.3*inch)
    para('Fixed-coordinate peroxide scans. Dots are executed geometries; lines aid reading. Each curve uses its own energy at the common 90-degree anchor. FCI is available in STO-3G. The larger-basis CCSD(T) curves are approximate correlated comparators, not certified lower bounds or complete-basis truth.','CaptionX')

    page();heading('4. Basis, reference and numerical sensitivity')
    rows=[]
    for curve in [st,bridge,dz,tz]:
        sm=curve['summary'];p0=next(p for p in curve['points'] if p['angle_deg']==0)
        rows.append([curve['basis']+' / '+curve['reference_method'],angles(sm['sampled_minimum_angles_deg']),f(sm['skew_minus_trans_kcal_mol'],5),f(p0.get('envelope_width_kcal_mol'),5),f(p0.get('envelope_miss_kcal_mol'),5)])
    table(['Basis / comparator','Sampled minimum','Skew - trans kcal/mol','0-90 DFT span','0-90 envelope miss'],rows,[1.55*inch,1.4*inch,1.2*inch,1.2*inch,1.2*inch])
    para('The skew-trans contrast is the lowest available reference energy among 90, 105, 120 and 135 degrees minus the 180-degree value. A negative value favors one sampled skew geometry. This diagnostic does not interpolate an equilibrium angle or optimize any other coordinate.')
    para('The original 0-to-90-degree contrast diagnoses a numerical envelope discrepancy. The 0-degree geometry lies far above the near-minimum set at the declared tolerances, so this contrast alone does not demonstrate a harmful screening exclusion. Competitive-set omissions, evaluated separately below, are the consequential decision endpoint.')
    para('The envelope miss decreases from STO-3G to each larger basis, but rises again from cc-pVDZ to cc-pVTZ. This nonmonotonic trend precludes a claim that the discrepancy disappears or that the two larger bases establish convergence. Their difference is observed sensitivity, not a rigorous error bar.','SmallText')
    para(f'The STO-3G bridge compares CCSD(T) with the exposed FCI curve on identical coordinates and basis. Its maximum absolute 90-degree-anchored discrepancy is {f(bridge_error,6)} kcal/mol. The bridge helps separate reference-method substitution from orbital-basis change in this example. It does not provide an error bound for CCSD(T) in cc-pVDZ or cc-pVTZ.')
    quality=[]
    for basis,diag in b['CCSDT_diagnostics'].items():
        quality.append([basis,diag['converged_CCSDT_records'],f(diag['T1_max'],5),f(diag['D1_max'],5),angles(diag['heuristic_warning_angles_deg']) if diag['heuristic_warning_angles_deg'] else 'None'])
    table(['Basis','Converged CCSD(T)','Largest T1','Largest D1','Warning angles'],quality,[1.1*inch,1.4*inch,1.05*inch,1.05*inch,1.95*inch])
    para('T1 and D1 thresholds are warning rules, not accuracy certificates. Convergence and orbital stability are separate diagnostics. Passing them does not establish a correct molecular geometry, force, barrier or exchange-correlation approximation. Flagged rows remain in the evidence.')
    if b['grid_checks']:
        mx=max(abs(r['grid5_minus_grid4_kcal_mol']) for r in b['grid_checks'])
        cx=max((abs(r['grid_change_0_minus_90_kcal_mol']) for r in b['grid_contrasts']),default=0.)
        para(f'The recorded {len(b["grid_checks"])} grid sensitivity entries have a largest absolute grid-5 minus grid-4 energy shift of {f(mx,6)} kcal/mol. For the available 0-to-90-degree contrasts, the maximum change is {f(cx,6)} kcal/mol. This checks the specified geometries; it is not a uniform bound over an unsampled molecular surface.')

    page();heading('5. Consequences for the retained candidate set')
    para('The prespecified screens are top one, top two, an energy window for each functional, the union of the three windows, unanimous dominance, and retaining all inputs. No policy is fitted to the new references. Tolerances are 0.1, 0.5 and 1.0 kcal/mol. Every omission is reported even when it reduces apparent work.')
    image(plots['retention'],6.45*inch)
    para('Tolerance 0.5 kcal/mol against the cc-pVTZ CCSD(T) comparator, using common angles. Filled teal squares are retained; pale squares are excluded; red squares are omitted competitive inputs. Outlines identify comparator-competitive inputs. This is a deterministic case study, not an estimate of a population failure rate.','CaptionX')
    para('The full machine-readable policy table includes the complete retained and competitive rosters, exact-minimum retention, omissions, and all three tolerances. Cross-basis failures test transfer of the screening decision between model Hamiltonians. Same-basis failures test the approximation relative to that basis\'s correlated comparator. The distinction is preserved in the interactive page and export.')

    page();heading('5.1 The declared competitive-set endpoints')
    endpoint_rows=[]
    endpoint_policies=[p for p in b['policies'] if p['reference_basis']=='cc-pvtz' and p['reference_method']=='CCSD(T)' and p['policy']=='Unanimous dominance']
    for delta in [.1,.5,1.]:
        for source_basis in ['sto-3g','cc-pvdz','cc-pvtz']:
            p=next(p for p in endpoint_policies if p['source_basis']==source_basis and p['delta_kcal_mol']==delta)
            endpoint_rows.append([source_basis,f(delta,1),f"{p['retained_count']} / {p['pool_size']}",f"{p['competitive_retained_count']} / {p['competitive_count']}",angles(p['omitted_competitive_angles_deg']) if p['omitted_competitive_angles_deg'] else 'None','Yes' if p['exact_minimum_retained'] else 'No'])
    table(['Screening basis','Tolerance kcal/mol','Retained / all','Competitive retained','Competitive omissions','Minimum retained'],endpoint_rows,[1.0*inch,.85*inch,1.05*inch,1.15*inch,1.5*inch,1.0*inch])
    para('Unanimous dominance against the full thirteen-angle cc-pVTZ CCSD(T) comparator. All three tolerances were declared before the new calculation. The 0.5 kcal/mol figure on the previous page is one display setting, not a replacement primary endpoint selected after observing the results.','CaptionX')
    para('The distinction between endpoints is visible here: a rule can retain the sampled minimum while omitting another input that falls within the declared competitive tolerance. Reporting only whether the minimum survives would hide that loss. Conversely, a successful complete-set result at a wider tolerance is retained in the report rather than omitted from the narrative.')
    pairs=[]
    for p in endpoint_policies:
        u=next(q for q in b['policies'] if q['source_basis']==p['source_basis'] and q['reference_basis']==p['reference_basis'] and q['reference_method']==p['reference_method'] and q['delta_kcal_mol']==p['delta_kcal_mol'] and q['policy']=='Union of three delta windows')
        pairs.append(p['retained_angles_deg']==u['retained_angles_deg'])
    if all(pairs):
        para('The union-of-windows rule and unanimous dominance happen to produce identical retained sets for these nine displayed comparisons. That is an observed property of this scan, not a general equivalence theorem for arbitrary multi-model data.')
    para('The complete export also includes each functional\'s top-one, top-two and tolerance-window rules, the same-basis STO-3G FCI and CCSD(T) comparisons, and retaining every candidate. These deterministic comparisons do not supply a failure probability for future molecules.')

    page();heading('6. A direct certificate for exclusion')
    para('Let H_i be an explicitly defined real symmetric matrix for candidate i and let E_i be its minimum Rayleigh quotient over the target singlet subspace. For a feasible nonzero singlet vector v_b at any candidate b, set U = (v_b^T H_b v_b)/(v_b^T v_b). The variational principle gives min_i E_i &lt;= E_b &lt;= U.')
    para('<b>Exclusion rule.</b> If the shifted matrix <b>H<sub>i</sub> − (U + δ)I</b> is positive definite on the full represented space, candidate i cannot belong to the δ-competitive set.')
    para('<b>Proof.</b> Positive definiteness implies every normalized state in the full space has energy strictly greater than U + delta. The statement also holds in any subspace, including the singlet subspace. Therefore E_i &gt; U + delta &gt;= min_j E_j + delta. The inequality is strict, so equality at the competitive boundary is retained. If positivity is not verified, the algorithm retains the candidate; it does not infer safety from an unsuccessful calculation.')
    sub('How the incumbent is chosen')
    para('Every H4 geometry first receives the same two-guess Hartree-Fock procedure. The incumbent is the geometry with the smallest exact Rayleigh quotient of its closed-shell determinant in the canonical matrix. In the primary policy, a six-dimensional subspace spanned by paired closed-shell determinants refines that one incumbent. A numerical eigensolver proposes a vector; its final Rayleigh quotient is recomputed exactly as a rational number. Normalization and eigensolver accuracy are not assumed.')
    para('Each paired determinant is annihilated by the spin-raising operator exactly and has M_s = 0; its linear combinations are singlets. The exclusion test uses the larger M_s = 0 space. Positivity there implies positivity on the singlet subspace even if binary rounding slightly breaks exact commutation of the matrix with spin operators. The numerical spin diagnostic is supplementary evidence, not a premise of the proof.')
    sub('What a chemical extension would need')
    para('If independently valid additive target-energy error bounds epsilon_i were available, a transported exclusion would require a margin covering both candidate and incumbent uncertainty: a lower bound for candidate i greater than U + delta + epsilon_i + epsilon_b. An observed difference between two basis calculations is not such a uniform bound. The current certificate makes no unproved transfer from the finite matrix to the complete-basis molecule.')

    page();heading('7. Exact arithmetic and independent checking')
    para('The canonical matrix is the binary64 result of symmetrizing the independently assembled electronic Hamiltonian and adding the binary64 nuclear-repulsion energy to its diagonal. Each final binary64 coefficient is interpreted as its exact dyadic rational value. That matrix is a fully specified mathematical object. No claim is made that integral generation, coordinate rounding, orbital transformation or basis truncation has zero physical error.')
    para('The first certificate stage computes an exact Gershgorin lower bound. If it does not exceed the threshold, exact rational LDL^T factorization is attempted. Strictly positive diagonal pivots and a unit lower-triangular L prove positivity. An independent verification routine reconstructs every lower-triangle entry of L D L^T and checks exact equality with H - threshold I. A nonpositive pivot is inconclusive for exclusion and preserves the input.')
    para('A small residual from an approximate eigenpair is deliberately not accepted as a ground-state certificate. A zero residual can describe an excited state. The implementation includes an explicit counterexample test and requires a genuine lower-bound argument or positive-definiteness proof.')
    sub('Numerical evidence and limits')
    table(['Check','Recorded outcome'],[['FCI reference convergence',str(c['verification']['all_fci_converged'])],['Largest FCI residual / Hartree',f"{c['verification']['max_fci_residual']:.3e}"],['Largest dense-FCI energy difference / Hartree',f"{c['verification']['max_abs_dense_reference_difference']:.3e}"],['All competitive reference inputs retained',str(c['verification']['all_competitive_retained'])],['Primary successful exclusion proofs',str(len(positive))]], [3.7*inch,2.85*inch])
    para('Independent dense diagonalization and the PySCF singlet FCI solver agree to the recorded precision on all ten geometries. They share the transformed integral data. This comparison checks assembly, spin handling and diagonalization; it does not independently validate the electronic-integral engine. The exact certificate is for the recorded matrix, whereas the FCI audit uses ordinary numerical convergence tolerances.')
    para('The protocol, matrix coefficients in hexadecimal binary64 form, exact thresholds, positive pivots, factorization digests, solver logs and reference ordering are included. A reproducible checker can reconstruct the proof from those inputs. The primary exclusion records were saved before new reference calls; the geometries and older outcomes were already exposed development evidence.')

    page();heading('8. Exact integer congruence: a faster proof')
    para('The original rational factorization showed that correct proof construction could cost much more than the reference kernels. A separately frozen development amendment therefore changed the proof representation while preserving the matrices, incumbent rules, threshold and exclusion criterion. This amendment was designed after the original cost result was known. It is an implementation experiment on the same exposed data, not a fresh validation set.')
    sub('An untrusted numerical proposal, checked with integers')
    para('Write A = H - (U + delta) I. A binary64 Cholesky factorization and triangular solve propose a square matrix Q. No accuracy property of that proposal is trusted. The exact rational coefficients of A and the dyadic coefficients of Q are converted to integer matrices by clearing positive denominators: A = A_int / d_A and Q = Q_int / d_Q.')
    para('<b>B_int = Q_int A_int Q_int<super>T</super></b> is then formed using integer arithmetic. For every row i, the verifier requires the exact strict inequality <b>(B_int)_ii - sum_(j != i) |(B_int)_ij| &gt; 0</b>. Symmetry and these positive Gershgorin margins establish B_int &gt; 0.')
    para('<b>Why this proves the original claim.</b> If Q_int were singular, its congruence could not be positive definite. Thus the verified positive B_int forces Q_int to be invertible. Congruence by an invertible matrix preserves positive definiteness, so A_int and A are positive definite. The argument does not rely on the numerical inverse being accurate. A failed Cholesky proposal, nonfinite proposal, or unsuccessful exact margin test retains the candidate.')
    para('The independent verifier reconstructs A_int, Q_int and B_int from the stored matrix, exact threshold and witness. It uses pure Python integer multiplication with the opposite association, Q_int (A_int Q_int<super>T</super>), then checks the matrix digests and every positive margin. Stored numerical margins are not accepted as premises. The complete integer witness and scales are preserved in the release.')
    para('A subsequent portability audit adds the exact dyadic incumbent vector as a sidecar. Reconstructing its Rayleigh quotient matches the frozen upper bound exactly. A standard-library-only checker verifies the vector, exact singlet support, U + delta threshold, all matrix digests, and each integer exclusion witness without PySCF, NumPy or a numerical eigensolver. This additional audit does not replace the original measured operational timings.','SmallText')
    table(['Implementation check','Observed result'],[['Verified integer witnesses','11 across the two declared incumbent policies'],['Positive exact margins per successful witness','36 of 36'],['Paired-incumbent retained set','Identical to the original six-exclusion result'],['Paired policy including independent verification',f(fast['timings']['measured_policy_seconds'],6)+' seconds'],['Original Fraction policy / amended policy',f(fast['accounting']['fraction_policy_to_integer_policy_ratio'],2)+' times']],[3.7*inch,2.85*inch])
    para('This is an exact-arithmetic implementation of established positive-definiteness reasoning, not a new theorem. The observed timing ratio compares recorded executions rather than repeated isolated performance trials. The amendment reuses the original molecular setup and reference measurements when constructing a complete-workflow estimate.','SmallText')

    page();heading('9. Executed exclusions and the wrong incumbent')
    image(plots['certificate'])
    para('The horizontal line is the incumbent variational upper bound plus 1 mEh. Energies shown are the later dense-matrix audit. Exclusion colors come from the earlier exact proof, not from thresholding the displayed audit labels.','CaptionX')
    retained_widths=[x['geometry']['coordinate_value'] for x in c['cases'] if x['geometry']['geometry_id'] in primary['retained_geometry_ids']]
    best=min(c['cases'],key=lambda x:x['reference']['energy_hartree'])
    para(f'The primary policy retains rectangle widths {", ".join(f"{x:g}" for x in retained_widths)} angstrom. The initial Hartree-Fock incumbent is width 0.8 angstrom, while the audited FCI minimum is width {best["geometry"]["coordinate_value"]:g} angstrom. The certificate does not need the initial ranking to be correct to retain the true minimum: it needs a valid variational upper bound and valid exclusion proofs. The remaining candidates are unresolved, rather than declared equivalent or guaranteed competitive.')
    rows=[]
    for p in sorted(c['policies'],key=lambda x:(x['mode'],x['delta_hartree'])):
        rows.append([p['mode'].replace('_',' '),f(p['delta_hartree']*1000,0),p['excluded_count'],len(p['retained_geometry_ids']),'Yes' if p['all_reference_competitive_retained'] else 'No',f(p['accounting']['pipeline_to_full_fci_ratio'],2)])
    table(['Incumbent','Tolerance mEh','Excluded','Retained','Complete retention','Cost / full FCI'],rows,[1.7*inch,.8*inch,.75*inch,.75*inch,1.25*inch,1.3*inch])
    para('The 0 and 5 mEh settings and the unrefined RHF incumbent are declared sensitivity analyses. Only the primary paired-incumbent 1 mEh proof sequence precedes the new reference audit. Secondary algorithms use no reference energy as an input, but they are development analyses on an exposed scan.')

    page();heading('10. Complete computational cost')
    image(plots['cost'])
    a=primary['accounting']
    fa=fast['accounting']
    table(['Component','Original LDL, s','Integer amendment, s'],[['Shared molecular setup, RHF and integrals',f(a['shared_rhf_and_integrals_seconds'],6),f(fa['shared_rhf_and_integrals_seconds'],6)],['Dense matrix assembly and exact conversion',f(a['screening_matrix_setup_seconds'],6),f(fa['matrix_setup_seconds'],6)],['Policy, proof construction and independent checks',f(a['observed_policy_and_verification_seconds'],6),f(fa['measured_new_policy_seconds'],6)],['Retained reference kernels and diagnostics',f(a['retained_reference_seconds'],6),f(fa['retained_reference_seconds'],6)],['Total composed pipeline',f(a['composed_pipeline_seconds'],6),f(fa['composed_pipeline_seconds'],6)],['Full reference baseline',f(a['composed_full_fci_seconds'],6),f(fa['composed_full_fci_seconds'],6)]],[3.65*inch,1.4*inch,1.5*inch])
    para('These are sums of measured components from single executions, not repeated randomized timing trials. Both reference totals include kernels and their diagnostics. The screen also pays for matrix assembly, exact conversion, proof construction and proof verification. Installation, serialization, manuscript work and excluded-label auditing are outside this operational comparison. Exact certification and numerical FCI provide different assurance; this is not a matched-assurance performance theorem.')
    para(f'The integer amendment reduces the policy cost from {f(a["observed_policy_and_verification_seconds"],6)} to {f(fa["measured_new_policy_seconds"],6)} seconds. It still has a composed cost {f(fa["pipeline_to_full_fci_ratio"],3)} times the full-reference baseline. Shared setup, matrix assembly and reference components are reused from the original execution; the amended pipeline was not timed as a new end-to-end molecular run. Neither version demonstrates total computational savings.')
    para('This benchmark is deliberately small. Matrix construction scales poorly with determinant-space dimension, and exact arithmetic can suffer integer growth. Six exclusions make six reference calls unnecessary in the proposed operational policy, but all ten were executed for audit. The avoidable kernels are inexpensive here. No production speedup or industrial feasibility follows from the lower reference-call count.')
    page();heading('10.1 Molecular screening: when a simple rule pays')
    molecular_rows=[]
    for delta in [.1,.5,1.]:
        for sb,label in [('cc-pvdz','PBE0 top 2'),('cc-pvdz','Union of three delta windows'),('cc-pvtz','Union of three delta windows')]:
            p=next(p for p in b['policies'] if p['source_basis']==sb and p['reference_basis']=='cc-pvtz' and p['reference_method']=='CCSD(T)' and p['delta_kcal_mol']==delta and p['policy']==label)
            cost=p['cost']
            molecular_rows.append([sb+' / '+('PBE0 top 2' if label=='PBE0 top 2' else '3-method union'),f(delta,1),f(cost['total_component_replay_seconds'],3),f(cost['ratio_to_full_reference'],3),f"{p['competitive_retained_count']} / {p['competitive_count']}",angles(p['omitted_competitive_angles_deg']) if p['omitted_competitive_angles_deg'] else 'None'])
    table(['Screening rule','δ, kcal/mol','Component cost, s','Cost / all references','Competitive retained','Omitted angles'],molecular_rows,[1.55*inch,.75*inch,1.05*inch,1.05*inch,1.0*inch,1.15*inch])
    simple=next(p for p in b['policies'] if p['source_basis']=='cc-pvdz' and p['reference_basis']=='cc-pvtz' and p['policy']=='PBE0 top 2' and p['delta_kcal_mol']==.1)
    sc=simple['cost']
    para(f'The prespecified cc-pVDZ PBE0 top-two rule keeps the two cc-pVTZ-competitive inputs at 0.1 kcal/mol. Its measured component-cost replay is {f(sc["total_component_replay_seconds"],3)} seconds against {f(sc["full_reference_baseline_seconds"],3)} seconds for all cc-pVTZ reference workflows, or {f(100*(1-sc["ratio_to_full_reference"]),2)}% less component work. At wider tolerances the same two retained angles omit additional competitive inputs. The favorable narrow-tolerance observation is reported without promoting it into a fitted winner or an independent performance guarantee.')
    para('The three-functional union pays for all three screening methods. A narrower retained list can therefore cost more than direct reference evaluation. Each row shows the complete-set retention endpoint beside its cost, so a cheap but incomplete result is not silently compared to full retention as equal-risk acceleration.')
    sub('Scope of the timing comparison')
    para('These are measured component-cost replays of fixed policies, not executed adaptive runtimes. Required RHF, CCSD and triples components are counted once per retained reference. Whole-case totals additionally include molecular construction, record I/O and small diagnostic overhead that is not assigned separately to policies. Archived STO-3G times are not mixed with current-host times.')
    para('The recorded functional costs include the two initial guesses, documented retries and orbital-stability checks. Stability diagnostics materially affect these small-system timings. These values must not be described as a general comparison of isolated DFT energy evaluation with coupled-cluster complexity. All reference energies were also evaluated for the scientific audit; the actual study did not save their execution cost.')

    page();heading('11. Earlier audit and scientific interpretation')
    para('The recovered adversarial audit is included by its published source identity [6]. It already established that the complete graph formed from maximum model-wise pair differences has the same retained set as direct unanimous dominance. Shortest-path closure adds no information for that construction. A general constraint engine can still accept genuinely additional constraints, but naming a graph does not create evidence.')
    para('That audit also followed synthetic policies through terminal verification and fallback. Under deliberately misspecified bounds, their apparent intermediate advantages disappeared: all tested policies matched zero acquisition on the final per-pool outcomes, with three silent omissions remaining. The current work therefore evaluates a different premise: a direct algebraic proof for a supplied matrix. It does not retrofit empirical validity onto the earlier raw model envelopes.')
    sub('What these experiments resolve')
    para('The basis experiment tests how a screening decision changes when the energy model changes. The Hamiltonian experiment shows how an exclusion can follow from checked finite-dimensional premises. The cost experiment tests whether that checked decision is useful computationally. These questions are related, but success on one does not imply success on the others.')
    sub('What remains unresolved')
    para('The chemical study contains one exposed molecule and dependent fixed-geometry points. The certificate study contains a small exposed H4 scan. Neither evaluates transfer to new chemical families, realistic conformer populations, material phases or industrial system sizes. CCSD(T) is an approximate comparator; the finite-matrix proofs do not bound its error or the error of a finite orbital basis. Nuclear forces were not evaluated in these studies.')
    para('The experimental criterion for a practical acquisition layer remains concrete: preserve the declared competitive set on an untouched workload, at matched scientific risk, while reducing the complete measured cost compared with conservative fixed rules and direct evaluation. A narrower shortlist, a stronger-looking visualization or a proof whose construction costs more than the calculation it avoids does not meet that criterion.')

    page();heading('12. Reproduction, provenance and references')
    para('The release preserves original observations and identifies the two new studies separately. The basis protocol was locally frozen before new quantum labels; the exact-matrix protocol was locally frozen before its primary calculation. Subsequent amendments and analysis code have distinct identities. The protocol is not described as externally preregistered, and the exposed development pools are not described as held-out chemistry.')
    table(['Artifact','Location in the source package'],[['Peroxide protocol and runner','research/basis_stress_2026_11_29/'],['Peroxide raw records and logs','research/basis_stress_2026_11_29/results/'],['Exact matrix protocol, engine and records','research/hamiltonian_certificates_2026_11_29/'],['Report builder and figures','research/decision_study_2026_11_29/'],['Prior adversarial audit','research/referee_audit_2026_11_29/'],['Machine-readable workbench data','dist/decision-study-data.json (blindspot/ on GitHub)']],[2.35*inch,4.2*inch])
    para('The live page performs descriptive analysis of recorded values. It does not run a quantum calculation in the browser or hide the reference labels. Dataset and asset identities are preserved with hashes, and downloads are checked against their complete content digest. The reproduction commands and exact input identities are recorded in the accompanying README.')
    sub('References')
    refs=[
        ('1','D. Cremer, Theoretical determination of molecular structure and conformation. I. The role of basis set and correlation effects in calculations on hydrogen peroxide. J. Chem. Phys. 69, 4440 (1978).','https://doi.org/10.1063/1.436434'),
        ('2','P. Malyszek and J. Koput, Accurate ab initio potential energy surface and vibration-rotation energy levels of hydrogen peroxide. J. Comput. Chem. 34, 337-345 (2013; online 2012).','https://doi.org/10.1002/jcc.23137'),
        ('3','J. Wellendorff et al., Density functionals for surface science: Exchange-correlation model development with Bayesian error estimation. Phys. Rev. B 85, 235149 (2012).','https://doi.org/10.1103/PhysRevB.85.235149'),
        ('4','S. M. Rump, Verification of positive definiteness. BIT Numerical Mathematics 46, 433-452 (2006).','https://doi.org/10.1007/s10543-006-0056-1'),
        ('5','PySCF documentation: coupled cluster, density-functional theory and configuration interaction. Software version and implementation details are pinned in the execution records.','https://pyscf.org/user/cc.html'),
        ('6','Erkidu, When agreement cannot certify an energy decision. Adversarial research audit, version 0.3, 29 November 2026. Published source commit 2f651a94510d7bee8931086b455d341d6134ad02.','https://github.com/hasan1s7/adaptive-quantum-chemistry/commit/2f651a94510d7bee8931086b455d341d6134ad02')]
    for n,text,url in refs:para(f'[{n}] {escape(text)} {link(url,"Source")}.','SmallText')

    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#cbd5da'));canvas.setLineWidth(.4)
        canvas.line(48,letter[1]-35,letter[0]-48,letter[1]-35)
        canvas.setFont('Sans',7.5);canvas.setFillColor(colors.HexColor('#566a75'))
        canvas.drawString(48,letter[1]-27,'ERKIDU | BASIS SENSITIVITY AND VERIFIED EXCLUSION')
        canvas.drawString(48,27,'Executed development studies | 29 November 2026')
        canvas.drawRightString(letter[0]-48,27,str(doc.page));canvas.restoreState()
    path=OUT/'Erkidu-Decision-Evidence.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=letter,rightMargin=48,leftMargin=48,topMargin=51,bottomMargin=45,
                          title='Exact exclusion certificates and basis sensitivity in molecular screening',
                          author='Erkidu research report for Hasan Laith and Ahmad Alsheikh')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    PUBLIC.mkdir(parents=True,exist_ok=True)
    (PUBLIC/path.name).write_bytes(path.read_bytes())
    html='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Erkidu | Exact exclusion and basis sensitivity</title><style>
    *{box-sizing:border-box}body{margin:0;color:#1e303b;background:#fff;font:18px/1.65 Georgia,serif}main{max-width:900px;margin:auto;padding:40px 28px 80px}nav{font:16px/1.5 system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:24px;padding-bottom:32px;border-bottom:1px solid #d6dfe3;margin-bottom:40px}a{color:#236b72;text-underline-offset:3px}h1{font-size:clamp(32px,5vw,48px);line-height:1.15;letter-spacing:-.02em}h2{font-size:28px;line-height:1.3;margin:30px 0 20px}h3{font:700 18px/1.5 system-ui,sans-serif;color:#236b72;margin:28px 0 12px}p{margin:0 0 20px}.LabelX{font:700 13px/1.5 system-ui,sans-serif;letter-spacing:.08em;color:#236b72}.SmallText,.CaptionX{font-size:15px;line-height:1.6}.CaptionX{font-family:system-ui,sans-serif;color:#50626c}hr{border:0;border-top:1px solid #d6dfe3;margin:45px 0}figure{margin:24px 0}img{max-width:100%;height:auto}.table-scroll{overflow:auto;margin:24px 0}table{width:100%;min-width:580px;border-collapse:collapse;font:15px/1.5 system-ui,sans-serif}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #d6dfe3;padding:12px}th{background:#e9eff1}footer{border-top:1px solid #d6dfe3;padding-top:24px;font:14px/1.6 system-ui,sans-serif;color:#50626c}@media print{nav{display:none}body{font-size:11pt}h2{break-before:page}main{padding:0;max-width:none}table{min-width:0;font-size:9pt}figure{break-inside:avoid}}
    </style></head><body><main><nav aria-label="Research navigation"><a href="index.html">Interactive research workbench</a><a href="download.html?asset=paper">Download PDF</a><a href="download.html?asset=reproduction">Reproduction package</a></nav>'''+''.join(html_story)+'''<footer>Erkidu research report. Generated from the same recorded evidence and manuscript source as the PDF. Executed development studies, 29 November 2026.</footer></main></body></html>'''
    (PUBLIC/'decision-evidence.html').write_text(html)
    print(json.dumps({'pdf':str(path),'bytes':path.stat().st_size,'figures':{k:str(v) for k,v in plots.items()}},indent=2))


if __name__=='__main__':main()
