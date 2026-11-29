"""Build the research note and scientific figures from executed, recorded data.

No result is synthesized by this renderer. Run after the electronic study,
envelope audit and independent verification files have been copied into research/.
"""
from pathlib import Path
from html import escape
import json
import math
import statistics

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table, TableStyle, KeepTogether
from reportlab.lib.units import inch


ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / ('dist' if (ROOT / 'dist/index.html').exists() else 'blindspot')
FIG = DIST / 'figures'
OUT = ROOT / 'output/pdf'
STUDY = ROOT / 'research/electronic_structure/results_resolved/electronic_structure_results.json'


def load(path):
    return json.loads(path.read_text())


def format_num(value, places=3):
    return 'unavailable' if value is None else f'{value:.{places}f}'


def figures(study):
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.labelcolor':'#263640','text.color':'#263640',
                         'axes.edgecolor':'#7c8b93','axes.titleweight':'medium','savefig.facecolor':'white'})
    palette={'RHF':'#9b9b9b','PBE':'#16698f','PBE0':'#1f303b','B3LYP':'#ba702e'}
    for kind in ('relative_energies','relative_errors'):
        fig, axes=plt.subplots(2,2,figsize=(9.2,6.3),layout='constrained')
        for ax,panel in zip(axes.flat,study['curves']):
            pts=panel['points']; x=np.array([p['x'] for p in pts]); ref=np.array([p['reference_relative_kcal_mol'] for p in pts])
            low=np.array([p['envelope_low_kcal_mol'] for p in pts]); high=np.array([p['envelope_high_kcal_mol'] for p in pts])
            offset=ref if kind=='relative_errors' else 0
            ax.fill_between(x,low-offset,high-offset,color='#b6d0de',alpha=.5,label='DFT envelope')
            if kind=='relative_energies': ax.plot(x,ref,'o-',ms=3,lw=1.9,c='#050b10',label='FCI')
            else: ax.axhline(0,color='#748089',lw=.8)
            for method in ('RHF','PBE','PBE0','B3LYP'):
                y=np.array([p['methods'][method]['relative_kcal_mol'] for p in pts])
                ax.plot(x,y-offset,marker='.',ms=3,lw=1.2,color=palette[method],label=method,ls='--' if method=='RHF' else '-')
            ax.set_title(f"{panel['system']} / {panel['basis']}",loc='left')
            xlabel='Torsion (degree)' if panel['system']=='H2O2' else ('Rectangle width a (Å)' if panel['system']=='H4' else 'H-H distance (Å)')
            ax.set_xlabel(xlabel); ax.set_ylabel('Relative error (kcal/mol)' if kind=='relative_errors' else 'Relative energy (kcal/mol)')
            ax.grid(axis='y',alpha=.16); ax.margins(x=.03)
        handles,labels=axes.flat[0].get_legend_handles_labels()
        fig.legend(handles,labels,ncol=len(labels),loc='outside lower center',frameon=False,fontsize=8)
        for suffix in ('png','svg','pdf'): fig.savefig(FIG/f'{kind}.{suffix}',dpi=180)
        plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(9.2,3.2),layout='constrained')
    x=np.linspace(-1.65,1.65,700)
    t=x+.5; step=np.empty_like(x); step[t<=0]=-1; step[t>=1]=1
    inside=(t>0)&(t<1); a=np.exp(-1/t[inside]); b=np.exp(-1/(1-t[inside])); step[inside]=2*a/(a+b)-1
    v=(x*x-1)**2
    for bias,color in [(-.4,'#16698f'),(0,'#263640'),(.4,'#ba702e')]:
        axes[0].plot(x,v+bias*step,label=f'b = {bias:+.1f}',c=color,lw=1.6)
    axes[0].set(xlabel='Abstract coordinate x',ylabel='Constructed potential',ylim=(-.55,3.4),title='Same local derivatives; different well energies')
    axes[0].legend(frameon=False,fontsize=8)
    for center in (-1,1): axes[0].axvspan(center-.18,center+.18,color='#e7eef2',alpha=.65,zorder=-2)
    for p in study['envelope_summary']:
        axes[1].bar(p['panel_id'].replace('_','\n'),p['uncovered_points']/p['n_nonanchor_complete_points'],color='#245f7d',width=.62)
    axes[1].set(ylabel='Fraction outside DFT envelope',ylim=(0,1.08),title='Recorded non-anchor geometry points')
    axes[1].set_yticks([0,.25,.5,.75,1],['0%','25%','50%','75%','100%']); axes[1].grid(axis='y',alpha=.15)
    fig.savefig(FIG/'observability_and_envelope.png',dpi=180); fig.savefig(FIG/'observability_and_envelope.svg')
    plt.close(fig)


def build():
    study=load(STUDY)
    audit=load(ROOT/'research/relative_energy_audit/envelope_audit_results.json')
    theory=load(ROOT/'research/certificates/theory_verification.json')
    dense_path=ROOT/'research/certificates/independent_quantum_verification.json'
    dense=load(dense_path) if dense_path.exists() else None
    figures(study)
    OUT.mkdir(parents=True,exist_ok=True)
    fp=Path('/usr/share/fonts/truetype/dejavu')
    for name,file in [('Body','DejaVuSerif.ttf'),('BodyBold','DejaVuSerif-Bold.ttf'),('Sans','DejaVuSans.ttf'),('SansBold','DejaVuSans-Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fp/file)))
    pdfmetrics.registerFontFamily('Body',normal='Body',bold='BodyBold',italic='Body',boldItalic='BodyBold')
    pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansBold',italic='Sans',boldItalic='SansBold')
    ink=colors.HexColor('#25343d'); blue=colors.HexColor('#245f7d'); muted=colors.HexColor('#566771')
    styles={
      'title':ParagraphStyle('title',fontName='SansBold',fontSize=23,leading=28,textColor=ink,spaceAfter=14),
      'h1':ParagraphStyle('h1',fontName='SansBold',fontSize=15,leading=20,textColor=ink,spaceBefore=3,spaceAfter=12),
      'h2':ParagraphStyle('h2',fontName='SansBold',fontSize=11,leading=15,textColor=blue,spaceBefore=12,spaceAfter=6),
      'body':ParagraphStyle('body',fontName='Body',fontSize=9.4,leading=14.1,textColor=ink,spaceAfter=9),
      'small':ParagraphStyle('small',fontName='Sans',fontSize=7.9,leading=11.5,textColor=muted,spaceAfter=7),
      'cell':ParagraphStyle('cell',fontName='Sans',fontSize=8,leading=11,textColor=ink),
      'eq':ParagraphStyle('eq',fontName='Sans',fontSize=11,leading=17,textColor=blue,spaceBefore=8,spaceAfter=12,leftIndent=15),
    }
    story=[]; html=[]
    def p(text,style='body'):
        story.append(Paragraph(text,styles[style])); html.append(f'<p class="{style}">{text}</p>')
    def h(text):
        story.append(Paragraph(text,styles['h1'])); html.append(f'<h2>{text}</h2>')
    def sub(text):
        story.append(Paragraph(text,styles['h2'])); html.append(f'<h3>{text}</h3>')
    def page(): story.append(PageBreak()); html.append('<hr>')
    def table(headers,rows,widths):
        body=[[Paragraph(f'<b>{escape(str(c))}</b>',styles['cell']) for c in headers]]+[[Paragraph(escape(str(c)),styles['cell']) for c in r] for r in rows]
        tbl=Table(body,colWidths=widths,repeatRows=1,hAlign='LEFT')
        tbl.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9eff2')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.6,blue),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d5dfe4'))]))
        story.extend([tbl,Spacer(1,10)])
        html.append('<table><thead><tr>'+''.join('<th>'+escape(str(c))+'</th>' for c in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(c))+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>')
    def fig(name,caption,height=300):
        from PIL import Image as PILImage
        w,hh=PILImage.open(FIG/name).size; width=min(492,height*w/hh); ht=width*hh/w
        story.append(Image(str(FIG/name),width=width,height=ht)); story.append(Paragraph(caption,styles['small']))
        html.append(f'<figure><img src="figures/{name}" alt="{escape(caption)}"><figcaption>{caption}</figcaption></figure>')

    v=study['verification']; n=sum(x['n_nonanchor_complete_points'] for x in study['envelope_summary']); misses=sum(x['uncovered_points'] for x in study['envelope_summary'])
    p('ERKIDU / RESEARCH NOTE / 28 NOVEMBER 2026','small')
    p('Relative-energy reliability under shared approximation error','title')
    p('Matched-geometry electronic structure, conditional screening certificates, and complete reference accounting','h2')
    p('<b>Abstract.</b> Excluding a molecular or materials candidate is a statement about its energy relative to alternatives. A small spread across approximate methods does not establish that these relative energies are accurate. We executed restricted Hartree-Fock, three density-functional approximations and singlet full configuration interaction (FCI) on 43 geometry-basis cases representing 33 distinct nuclear geometries. The scans comprise H2 stretching in STO-3G and cc-pVDZ, an H4 rectangle distortion in STO-3G, and an unrelaxed H2O2 torsion in STO-3G. Each approximation and reference uses identical coordinates and basis, and each relative-energy curve uses a fixed, locally frozen anchor.')
    p(f'The anchored FCI reference lies outside the three-DFT min-max envelope at <b>{misses} of {n} non-anchor points</b>. For peroxide at 0° relative to the fixed 90° anchor, the DFT spread is 0.143 kcal/mol while the entire envelope misses FCI by at least 0.618 kcal/mol; all three restricted DFT solutions are internally and externally stable at both geometries. These correlated geometry samples are descriptive evidence, not a general chemical error probability. Separately, independent linear programming agrees with the classical difference-constraint screening implementation on {theory["independent_LP_candidate_feasibility_comparisons"]} candidate-feasibility comparisons. The audit checks where observed FCI differences invalidate raw method-spread bounds.')
    p('The deliverable is a reproducible finite-basis study, a tested conditional screening engine, and an inspectable research workbench. Shared-error failure, all-near-optimal identification and shortest-path constraint propagation have substantial prior art. This note does not establish a new physical mechanism, general chemical calibration or adaptive compute savings. [1-7]')
    table(['Evidence','What was executed','What it can establish'],[
      ['Electronic structure','215 primary method/geometry records; convergence and sensitivity ledger','Method discrepancies in the specified finite bases and states'],
      ['Mathematical engine','Difference-bound closure, witnesses and independent LP checks','Conditional correctness if simultaneous bounds are valid'],
      ['Archived materials','367 inputs / 103 pools; deterministic replay','Endpoint differences on exposed development data'],
      ['Constructed acquisition','Explicit synthetic errors and query ledger','Behavior under the declared assumptions']
    ],[88,180,224])
    p('Live workbench: <link href="https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/" color="#245f7d">hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/</link>','small')

    page(); h('1. Decision, evidence and prior work')
    p('For a fixed candidate pool with reference energies E, define the competitive set Sδ(E) as every input within δ of the lowest reference energy. Three questions must be distinguished: does the screen retain any acceptable input, at least one exact reference minimum, or every competitive input? A method can succeed at the first while failing the other two. This target is defined on recorded inputs; different inputs may relax to the same final structure.')
    p('Sδ(E) = { i : Eᵢ ≤ minⱼ Eⱼ + δ },     safe retention means Sδ(E) ⊆ R.','eq')
    p('Adding one constant to every candidate energy leaves Sδ unchanged. Thus a global energy-zero offset is harmless to ranking. The relevant failure is a candidate-dependent or basin-dependent error shared by several methods. Relative energies must be aligned before comparing methods with different energy zeros. This study subtracts each method’s own energy at the same fixed geometry, and also audits pairwise differences, which remove the gauge directly.')
    sub('Position relative to existing research')
    p('Finding every near-optimal option is an established decision objective in stochastic bandits [1]. Here the action is a deterministic reference-energy lookup, so stochastic repeated-sampling guarantees do not transfer automatically. Difference inequalities and shortest-path consistency are classical constraint-network machinery [2]. The certificate in Section 5 is a self-contained application of that machinery, with explicit energy conventions and rejection witnesses.')
    p('Shared deficiencies and correlated errors across interatomic potentials are already documented [3,4]. Misspecification-aware uncertainty and calibration have active prior work [5,6], and uncertainty-driven first-principles acquisition is established [7]. The useful test for Erkidu is narrower: can defensible relative-error bounds and acquired reference values preserve the complete competitive set while reducing total downstream work against strong simple comparators? The present calculations test the reliability premise; they do not yet demonstrate that computational benefit.')
    sub('Why use an exact-within-basis reference?')
    p('FCI diagonalizes the many-electron Hamiltonian in the selected finite orbital space [8]. That makes the reference definition explicit and removes one ambiguity in comparing approximate electronic energies at identical nuclear coordinates. The calculations remain subject to basis incompleteness, the nonrelativistic clamped-nuclei approximation, state selection and numerical convergence. An approximate DFT functional is not variationally bounded by finite-basis FCI, so an apparent DFT energy below FCI is not by itself an implementation error.')
    p('The H2 and H4 stretches intentionally expose restricted-state and correlation limitations. The peroxide scan adds a molecular torsion but uses a minimal basis and fixed bond lengths. None is a new chemical discovery. Their value here is a transparent, reproducible audit with a stronger reference than the earlier UFF/MMFF94 pilot.')

    page(); h('2. Frozen calculation protocol')
    p('The protocol and calculation source were hashed before the primary scan, after an explicitly labeled implementation/timing feasibility check. Two primary geometries had appeared in feasibility work. This is a local freeze, not an external preregistration or independent validation. All systems are neutral; FCI targets a singlet with no frozen core or pseudopotential. PySCF '+escape(study['metadata']['pyscf_version'])+' and LibXC '+escape(study['metadata']['libxc_version'])+' were used with two computation threads. [8-10]')
    table(['System','Sampled coordinate','Basis / anchor'],[
      ['H2','10 H-H distances, 0.50-3.00 Å','STO-3G; 0.74 Å'],
      ['H2','Same 10 nuclear geometries','cc-pVDZ; 0.74 Å'],
      ['H4 rectangle','10 widths, 0.80-2.00 Å; height 1.20 Å','STO-3G; width 0.80 Å'],
      ['H2O2','13 torsions, 0-180°, every 15°','STO-3G; torsion 90°']
    ],[88,232,172])
    p('Peroxide has fixed O-O 1.45 Å, O-H 0.97 Å and H-O-O 100°. The manifest contains all Cartesian coordinates and XYZ exports. These are unrelaxed scans. There is no optimization, zero-point correction, temperature, solvent or experimental reference. The two H2 basis panels share nuclear geometries and are not independent chemical families.')
    sub('Approximation and convergence settings')
    p('The primary approximations are RHF and restricted closed-shell PBE, PBE0 and B3LYP. Each restricted calculation starts from minao and atom guesses; the lowest converged restricted result is selected. The requested SCF energy tolerance is 10⁻¹⁰ Hartree, gradient tolerance 10⁻⁷, with 160 cycles per initial attempt and a documented fallback. Internal and external orbital stability are recorded; at most two internal follow-and-reoptimize attempts are allowed. External instabilities are flagged, never silently replaced by unrestricted results.')
    p('Primary DFT uses PySCF grid level 4. Six predetermined geometries receive grid level 5 checks for each DFT method. Exact functional strings and LibXC IDs are preserved: PBE (101 and 130), PBE0 (406; 25% exact exchange), and B3LYP (402; 20% exact exchange). The B3LYP alias convention is recorded explicitly. [9-12]')
    p('FCI uses the complete selected RHF molecular-orbital space and direct_spin0, requested energy tolerance 10⁻¹² Hartree, residual tolerance 10⁻⁹, 300 cycles and a Davidson subspace of 40. The explicit Hamiltonian residual, CI norm, natural occupations and spin expectation are recorded. Numerical retries, where required, are stored separately with a frozen amendment and original failed records. The findings use the resolved bundle with provenance to those attempts.')
    sub('Sensitivity and timing')
    p('Separate unrestricted PBE/PBE0/B3LYP points at stretched H2, square H4 and the peroxide anchor use opposite spin HOMO-LUMO rotations of ±0.2 radian. Their spin expectations and energy changes are reported without replacing the primary restricted curves. Timings distinguish SCF attempts, stability work, FCI transformation, kernel and diagnostics. FCI’s RHF dependency is included in the combined reference cost. Fixed-order local timings are not a scaling benchmark.')

    page(); h('3. Executed electronic-energy curves')
    fig('relative_energies.png','Figure 1. Recorded relative electronic energies. Each method is shifted by its own energy at the same fixed panel anchor. Shading is the range across PBE, PBE0 and B3LYP; it is not a confidence interval. Connecting segments guide inspection of the sampled points and do not establish unsampled extrema.')
    p('The energy differences, not the absolute energy zeros, determine a decision within each scan. The raw table retains total energies in Hartree, while curves use kcal/mol of molecules. Neither unit should be confused with the meV/atom units of the archived materials cohort. The H4 and H2O2 panels are not comparisons of independently optimized conformers.')
    table(['Panel','Non-anchor points','Outside DFT envelope','Largest envelope miss, kcal/mol'],[
      [x['panel_id'].replace('_',' / '),x['n_nonanchor_complete_points'],x['uncovered_points'],format_num(x['max_envelope_miss_kcal_mol'])] for x in study['envelope_summary']
    ],[145,95,110,142])
    p('Every anchor lies at zero for every method by construction; counting it as a successful coverage event would inflate the result. All reported envelope rates exclude anchors. The 39 remaining geometry-basis points are dependent points along four curves. No binomial confidence interval, iid p-value or generalization probability is inferred from this count.')

    page(); h('4. Relative errors and numerical evidence')
    fig('relative_errors.png','Figure 2. Signed relative-energy errors against FCI at matched coordinates and basis. The zero line is agreement with the finite-basis reference. A narrow shaded region displaced from zero indicates agreement among approximations without agreement with the reference.')
    table(['Panel','RHF max |error|','PBE max |error|','PBE0 max |error|','B3LYP max |error|'],[
      [x['panel_id'].replace('_',' / ')]+[format_num(x['method_statistics'][m]['max_absolute_relative_error_kcal_mol']) for m in ('RHF','PBE','PBE0','B3LYP')] for x in study['envelope_summary']
    ],[145,86,87,87,87])
    p('Table values are kcal/mol and descriptive maxima over the declared non-anchor grid. Changing the anchor changes these curve-error numbers; the following pairwise audit is anchor-independent. Restricted-state failure can dominate a stretched-system discrepancy. Unrestricted sensitivity results and stability flags are therefore essential to interpretation, rather than optional success filters.')
    page(); h('4.1 Numerical validation and execution cost')
    p(f"The original scan converged for 202/215 method records: all 13 peroxide FCI solves stopped without satisfying the requested convergence criterion, at explicit residuals 4.46-7.12 × 10⁻⁸ Hartree. A frozen numerical amendment tightened the Davidson linear-dependence cutoff without changing the physical Hamiltonians. All 13 retries converged. The largest retry energy change was {v['numerical_retry_max_absolute_energy_change_hartree']:.3g} Hartree; the original failures remain available.")
    p(f"The resolved maximum FCI residual is {v['max_fci_residual_norm']:.3g} Hartree; maximum |⟨S²⟩| is {v['max_abs_fci_spin_square']:.3g}. FCI ≤ RHF holds for {v['fci_rhf_comparisons']} cases. The largest checked grid-4/grid-5 total-energy change is {v['max_grid4_grid5_energy_difference_hartree']:.3g} Hartree. No restricted SCF record remains internally unstable; 58/172 have external-instability flags. Those flags describe orbital stability, not a calibrated energy error. At stretched H2, unrestricted sensitivity solutions lower the DFT energies by 91.96-133.62 mEh with ⟨S²⟩ approximately 1. The large stretching errors therefore cannot be interpreted as independent of the restricted ansatz.")
    sub('Independent Hamiltonian assembly')
    table(['Fixture','Determinants','|Independent energy - FCI|, Hartree'],[
      ['H2 / STO-3G, 0.74 Å',4,'8.88 × 10⁻¹⁶'],
      ['H4 / STO-3G, width 0.80 Å',36,'0'],
      ['H4 / STO-3G, width 1.20 Å',36,'4.44 × 10⁻¹⁵']
    ],[205,90,197])
    p('The independent verifier uses explicit fermionic operator signs and dense diagonalization of exported integrals. This checks matrix assembly, spin and solver conventions, not independent integral generation or basis convergence. Its largest eigenvector residual is 2.77 × 10⁻¹⁵.','small')
    sub('Cumulative wall-time ledger')
    ledger=load(ROOT/'research/electronic_structure/results_resolved/execution_accounting.json')
    table(['Measured scope','Seconds'],[
      ['Original primary workflows, including failed FCI and diagnostics',f"{ledger['primary_original_all_method_work_plus_fci_diagnostics_seconds']:.6f}"],
      ['Grid-level sensitivity workflows',f"{ledger['grid5_sensitivity_workflow_seconds']:.6f}"],
      ['Unrestricted sensitivity workflows',f"{ledger['uks_sensitivity_workflow_seconds_including_fresh_rhf']:.6f}"],
      ['Numerical retry workflows, including fresh RHF and diagnostics',f"{ledger['total_retry_recorded_work_seconds']:.6f}"],
      ['Sum of timed workflow components',f"{ledger['all_recorded_workflows_including_sensitivities_seconds']:.6f}"],
      ['Whole original + retry run elapsed time, including overhead',f"{ledger['total_measured_run_wall_seconds']:.6f}"]
    ],[377,115])
    p('These are nested accounting scopes: component sums must not be added to the whole-run elapsed total. Installation, feasibility, independent validation, analysis and publication are outside this run ledger. Two CPU threads were used. All-method selected-record timing summaries are distributed separately and are not cumulative spent cost.','small')

    page(); h('5. Conditional certificates for candidate exclusion')
    p('Represent simultaneous relative-energy bounds as a directed graph. An edge u → v with weight w means Eᵥ - Eᵤ ≤ w. Let C be the nonempty set of all energy vectors satisfying the edges, I the physical candidate nodes and d(u,v) the shortest-path distance, with +∞ for no path. Classical difference-constraint feasibility is equivalent to the absence of a negative cycle. [2]')
    p('<b>Proposition.</b> A candidate i can be δ-optimal for at least one E in C if and only if d(i,j) ≥ -δ for every physical candidate j. Consequently the following set is the smallest set that preserves all δ-competitive candidates for every admissible energy vector:')
    p('Rδ(C) = { i ∈ I : d(i,j) ≥ -δ for every j ∈ I }.','eq')
    p('<b>Proof.</b> Every feasible energy vector satisfies Eⱼ - Eᵢ ≤ d(i,j). If i is δ-optimal then Eⱼ - Eᵢ ≥ -δ, establishing necessity. For sufficiency, add an edge j → i of weight δ for each candidate j, encoding Eᵢ - Eⱼ ≤ δ. A new simple cycle contains at most one new edge because all such edges end at i. Its weight is at least d(i,j) + δ ≥ 0. The augmented graph therefore has no negative cycle and has a feasible vector in which i is δ-optimal. Every retained candidate has such a witness, so any uniformly safe retained set must include it.')
    p('An exclusion is inspectable: a path i → j with weight below -δ proves Eᵢ - Eⱼ &gt; δ under the supplied assumptions. The implementation returns both retained nodes and rejection paths. It can construct a possible energy vector for each retained candidate, making the converse testable.')
    sub('Queries, gauge and inconsistent evidence')
    p('An observation Eᵢ ∈ [yᵢ - ηᵢ, yᵢ + ηᵢ] is represented using an auxiliary energy-zero node. Paths may pass through it, but it is never a competing candidate. If the initial constraints contain only relative energies, the first absolute observation merely fixes a global gauge: it cannot shrink the possible competitive set. With K independently unbounded basin offsets, K absolute point-energy anchors are needed in the worst case, or K - 1 additional anchors after one has already been measured. K - 1 connected pairwise differences identify relative offsets directly.')
    p('If the true energy vector belongs to the initial constraint set, adding valid reference constraints preserves that fact under any adaptive query policy. The retention implication then holds at every step. The difficult scientific premise is simultaneous validity of the initial bounds. Ensemble agreement and marginal coverage do not establish it. A negative cycle after a new observation signals conflicting assumptions or numerics; it is not an empty-set success.')
    p(f"Independent validation: {theory['random_feasible_graphs']} seeded feasible graphs, {theory['independent_LP_candidate_feasibility_comparisons']} LP candidate-feasibility comparisons and {theory['explicit_possible_energy_witnesses_checked']} explicit witness vectors passed. Additional checks cover global energy shifts, the first-anchor corollary, inclusive tolerance boundaries, negative cycles, auxiliary nodes and query accounting. This is implementation validation of standard theory, not chemical calibration.")

    page(); h('6. Does method spread supply valid bounds?')
    p('For each ordered geometry pair (u,v), the development audit constructs an upper bound from the largest PBE/PBE0/B3LYP difference: wᵤᵥ = maxₘ[fₘ(v) - fₘ(u)]. Every method’s own energy vector satisfies these bounds, so the graph is feasible. That does not imply the FCI reference vector satisfies them. Reference energies are used only to audit these preconstructed bounds.')
    table(['Panel','FCI pair differences inside envelope','Uniform widening required, mEh'],[
      [x['panel_id'].replace('_',' / '),f"{x['covered_unordered_pair_count']} / {x['unordered_pair_count']}",format_num(1000*x['uniform_widening_to_include_observed_reference_hartree'])] for x in audit['panels']
    ],[160,180,152])
    p('Uniform widening is the smallest nonnegative addition to every directed edge that makes all recorded reference differences feasible. It uses all FCI labels after the calculation and is a diagnostic of misspecification, not a deployable calibration rule. The many pairs from one curve are dependent. Pair counts are not independent sample sizes.')
    rows=[]
    for panel in audit['panels']:
        for s in panel['screening_diagnostics']:
            rows.append([panel['panel_id'].replace('_',' / '),f"{1000*s['delta_hartree']:g}",f"{len(s['retained_geometry_ids'])}/{panel['candidate_count']}",len(s['reference_competitive_geometry_ids']),len(s['excluded_reference_competitive_geometry_ids'])])
    table(['Panel','δ, mEh','Retained','FCI competitive','Competitive omitted'],rows,[145,60,80,100,107])
    p('The tolerances 0, 1 and 5 mEh were fixed in the development analysis protocol before reading the completed primary bundle. They are diagnostic settings, not universal chemical thresholds. A shortlist that happens to retain the sampled FCI minimum still lacks a physical guarantee if the supplied bounds are violated. No reference-acquisition success is retrofitted to these curves.')

    page(); h('7. What local derivatives cannot identify')
    p('A smooth, confining example isolates the information issue. Define V₀(x,y) = (x² - 1)² + κy² with κ &gt; 0. Let s(x) be a smooth step equal to -1 for x ≤ -1/2 and +1 for x ≥ 1/2, and define Vᵦ = V₀ + b s. Because the added term is constant near both wells, every derivative of positive order agrees with V₀ in those neighborhoods. Yet the right-minus-left well energy is 2b.')
    p('Since |s| ≤ 1, the perturbation is bounded and Vᵦ remains confining, with Vᵦ ≥ -|b|. This corrects the globally unbounded behavior that a freely extrapolated quintic offset would have. The step used in the implementation is built from η(t) = exp(-1/t) for t &gt; 0 and η(t) = 0 otherwise, via s(x) = 2η(x + 1/2)/[η(x + 1/2) + η(1/2 - x)] - 1.')
    fig('observability_and_envelope.png','Figure 3. Left: an explicitly constructed smooth potential family; the shaded well neighborhoods have identical positive-order derivatives but different energy offsets. Right: actual non-anchor envelope misses in the electronic study. These are distinct evidence types; the constructed surface is not asserted to be a Coulombic molecular Hamiltonian.')
    p('If every committee member predicts V₀, committee disagreement is zero for every possible Vᵦ. Even exact local force and Hessian information near the two wells does not identify b. A force sample through the transition region can help because it connects the offsets; local measurements confined to separated basins cannot. With K disconnected observed regions, a graph of exact pairwise offsets has rank K - c when it has c connected components, leaving one undetermined constant per component.')
    p('This proposition is about a specified smooth-function class. Exact analyticity and exact information on connected domains can impose stronger uniqueness structure. Practical finite derivative samples do not provide that information. No claim is made that every constructed Vᵦ occurs as a molecular Born-Oppenheimer surface, or that this elementary observability argument is a new physical law.')

    page(); h('8. Archived evidence and the cost of acquisition')
    p('The materials replay is preserved as a separate evidence layer. It contains 367 recorded initial inputs in 103 composition pools across 93 chemical-system groups, with a 20 meV/atom competitive tolerance. All labels have been exposed. Historical train, calibration and test labels therefore remain development partitions for the present analysis. Model outputs and reference labels correspond to separately relaxed endpoints; they are not a matched-geometry quantum experiment.')
    table(['M3GNet screen','Any acceptable input','Exact minimum','Complete competitive set'],[
      ['Top one, all pools','103 / 103','80 / 103','45 / 103'],
      ['Top two, all pools','103 / 103','94 / 103','86 / 103'],
      ['Top one, historical test','30 / 30','23 / 30','11 / 30']
    ],[145,110,105,132])
    p('These endpoints explain why a headline about finding an acceptable candidate can conceal losses from the complete competitive set. A retrospectively chosen threshold that retains all known competitive inputs is a development comparator, not independent validation. Retained input counts are workload proxies and do not measure DFT runtime or distinct-phase discovery.')
    sub('Complete reference accounting')
    p('Under successful unit-cost lookups, if Q is the acquired set and R is the returned set, verifying every returned candidate requires |Q ∪ R| = |Q| + |R \\ Q| unique references. Counting only |R| ignores discarded acquisitions; adding |Q| + |R| double-counts acquired candidates still retained. Real compute accounting must add failed attempts, retries, unequal job costs, descriptor work and decision overhead.')
    p('In the preserved synthetic curvature scenario, four boundary acquisitions reduce the mean shortlist from 3.492 to 2.133 inputs while increasing mean total unique verification work from 3.492 to 4.172. That is a negative result for this cost objective. The workbench displays both axes and the zero-acquisition comparator. Constructed uncertainty models are not physical molecular validation.')
    original_wall=load(ROOT/'research/electronic_structure/results/run_completion.json')['wall_seconds']
    retry_wall=load(ROOT/'research/electronic_structure/retry_results/completion.json')['wall_seconds']
    p(f'The actual electronic-study ledger in Section 4.1 reports {original_wall:.2f} seconds for the whole original run and {retry_wall:.2f} seconds for numerical retries, totaling {original_wall+retry_wall:.2f} seconds. It includes unsuccessful originals and diagnostics. Selected-record timing summaries in the raw data have a different scope; their FCI values exclude diagnostics and replaced failures. That distinction prevents a successful retry from erasing spent work.')
    p('A stand-alone FCI reference job also requires its recorded RHF dependency. Small finite-basis FCI can be cheaper than DFT integration, so reference denotes fidelity here, not an assumed cost ranking. These timings do not establish large-system scaling. A future acquisition comparison must use the full ledger at a common scientific retention target, not the fastest selected successful attempt.')

    page(); h('9. Reproducibility, limits and decisive next test')
    p('The source package contains the locally frozen protocol and source hashes, Cartesian manifest, absolute energies, attempt-level timings, solver flags, numerical retry amendment, grid and unrestricted checks, and independent validation programs. The browser loads compressed recorded data; it does not run an electronic-structure solver. CSV exports contain measured records with explicit units, and figures are available as vector files.')
    p('Independent dense diagonalization reconstructs selected H2/H4 Hamiltonians using explicit fermionic creation and annihilation signs on fixed-Nα/Nβ determinants. It uses exported orthonormal one- and two-electron integrals and a separate matrix assembly/eigensolver from PySCF FCI. Agreement checks Hamiltonian conventions and eigensolver implementation for those cases; it does not independently validate the shared integral engine or every molecular scan point.')
    sub('What the evidence supports')
    p('Approximate methods can agree in relative-energy shape while missing the finite-basis FCI reference on the recorded grid. Raw ensemble spread is therefore an empirical object requiring validation before it is used as a simultaneous exclusion bound. Under valid supplied bounds, the graph certificate gives a logically inspectable retained set and rejection witnesses. The materials replay and acquisition simulation show why the scientific endpoint and complete query ledger must accompany a screening result.')
    sub('What remains unestablished')
    p('There is no independent chemical-family validation of the candidate-retention rule, no demonstrated large-system or industrial compute saving, no calibrated chemical coverage guarantee, and no complete-basis or experimental accuracy claim. Restricted-state artifacts, minimal basis limitations and the small number of molecular families constrain interpretation. Numerical retries improve execution reliability but do not create independent replication. The prior literature already covers shared model errors and related decision objectives; priority for a new theoretical or chemical contribution is not established.')
    sub('A falsifiable follow-up')
    p('Before collecting a new test set, specify one chemical task, candidate-generation rule, geometry/state reference protocol, tolerance and cost objective. Freeze the candidate-retention policy and calibrate simultaneous relative-error bounds using disjoint chemical families. Compare against retain-all, a fixed single method, fixed top-k, prediction windows, and model-window unions at the same required competitive-set coverage. Charge every reference attempt and all diagnostic work. Count failures by held-out family rather than treating nearby geometry points as independent replicates.')
    p('The decisive result is a favorable work-versus-complete-retention tradeoff on untouched families, with calibration and all costs included. If the added observations cannot remove more work than they cost, the acquisition claim fails. That outcome should remain publishable as a limitation of the method rather than being concealed by a shorter shortlist.')
    p('Data and source provenance: protocol SHA-256 '+study['metadata']['protocol_sha256']+'. The machine-readable manifests contain complete file hashes and recorded environment versions.','small')

    page(); h('References')
    refs=[
      ('Mason, B.; Jain, L.; Tripathy, A.; Nowak, R. Finding All ε-Good Arms in Stochastic Bandits. NeurIPS 33 (2020).','https://proceedings.neurips.cc/paper/2020/hash/edf0320adc8658b25ca26be5351b6c4a-Abstract.html'),
      ('Dechter, R.; Meiri, I.; Pearl, J. Temporal constraint networks. Artificial Intelligence 49, 61-95 (1991). DOI 10.1016/0004-3702(91)90006-6.','https://www.sciencedirect.com/science/article/pii/0004370291900066'),
      ('Deng and colleagues. Systematic softening in universal machine learning interatomic potentials. npj Computational Materials 11, 9 (2025). DOI 10.1038/s41524-024-01500-6.','https://www.nature.com/articles/s41524-024-01500-6'),
      ('Kurban, H.; Kurban, M. Materials foundation models fail together: Correlated errors and collective blind spots. Computational Materials Science 276, 115153. DOI 10.1016/j.commatsci.2026.115153. Accessible record assigns January 2027 issue; online date not independently established.','https://www.sciencedirect.com/science/article/pii/S0927025626006725'),
      ('Uncertainty quantification for misspecified machine learned interatomic potentials. npj Computational Materials (2025). DOI 10.1038/s41524-025-01758-4.','https://www.nature.com/articles/s41524-025-01758-4'),
      ('Ho, C. H.; Ortner, C.; Wang, Y. Flexible uncertainty calibration for machine-learned interatomic potentials. npj Computational Materials 12, 225 (2026). DOI 10.1038/s41524-026-02080-3.','https://pmc.ncbi.nlm.nih.gov/articles/PMC13322957/'),
      ('Vandermause and colleagues. On-the-fly active learning of interpretable Bayesian force fields for atomistic rare events. npj Computational Materials (2020). DOI 10.1038/s41524-020-0283-z.','https://www.nature.com/articles/s41524-020-0283-z'),
      ('PySCF documentation. Configuration interaction (CISD and FCI); FCI API and spin diagnostics. Accessed 28 November 2026.','https://pyscf.org/user/ci.html'),
      ('PySCF documentation. Density functional theory and functional aliases. Accessed 28 November 2026.','https://pyscf.org/user/dft.html'),
      ('Sun, Q. and colleagues. The Python simulations of chemistry framework: 10 years of an open-source quantum chemistry project. J. Chem. Phys. 165, 102502 (2026). DOI 10.1063/5.0337441.','https://doi.org/10.1063/5.0337441'),
      ('Lehtola, S.; Steigemann, C.; Oliveira, M. J. T.; Marques, M. A. L. Recent developments in libxc - A comprehensive library of functionals for density functional theory. SoftwareX 7, 1 (2018). DOI 10.1016/j.softx.2017.11.002.','https://doi.org/10.1016/j.softx.2017.11.002'),
      ('Perdew, J. P.; Burke, K.; Ernzerhof, M. Generalized Gradient Approximation Made Simple. Phys. Rev. Lett. 77, 3865 (1996). DOI 10.1103/PhysRevLett.77.3865.','https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.77.3865'),
      ('Adamo, C.; Barone, V. Toward reliable density functional methods without adjustable parameters: The PBE0 model. J. Chem. Phys. 110, 6158 (1999). DOI 10.1063/1.478522.','https://doi.org/10.1063/1.478522'),
    ]
    for i,(text,url) in enumerate(refs,1): p(f'[{i}] {escape(text)} <link href="{escape(url)}" color="#245f7d">Primary source</link>.','small')
    p('Original study records and verification outputs are primary sources for all new numerical results. The archived materials and synthetic results are identified as previous development evidence throughout; they are not counted as newly executed electronic-structure calculations.','small')

    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#d7e0e5')); canvas.line(54,43,558,43)
        canvas.setFont('Sans',7); canvas.setFillColor(muted); canvas.drawString(54,30,'ERKIDU | Relative-energy reliability | Development research note')
        canvas.drawRightString(558,30,str(doc.page))
    target=OUT/'relative-energy-reliability.pdf'
    doc=SimpleDocTemplate(str(target),pagesize=(612,792),rightMargin=60,leftMargin=60,topMargin=48,bottomMargin=57,
                          title='Relative-energy reliability under shared approximation error',author='Erkidu Research')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    (DIST/'relative-energy-reliability.pdf').write_bytes(target.read_bytes())
    style='body{max-width:880px;margin:50px auto;padding:0 22px;font:17px/1.65 Georgia,serif;color:#25343d}h1,h2,h3,.title{font-family:system-ui,sans-serif}.title{font-size:36px;line-height:1.2;font-weight:700}.h2,h3{color:#245f7d}table{width:100%;border-collapse:collapse;font:14px/1.5 system-ui,sans-serif;margin:24px 0}th,td{text-align:left;padding:10px;border-bottom:1px solid #ccd6dc}th{background:#e9eff2}img{max-width:100%}.small,figcaption{font:13px/1.6 system-ui,sans-serif;color:#566771}.eq{padding:15px;background:#f3f6f8;font-family:system-ui,sans-serif}a{color:#245f7d}hr{border:0;border-top:1px solid #d7e0e5;margin:40px 0}'
    (DIST/'relative-energy-reliability.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Erkidu | Relative-energy reliability</title><style>'+style+'</style><body><nav><a href="index.html">Interactive workbench</a> · <a href="relative-energy-reliability.pdf">Download PDF</a></nav>'+''.join(html)+'</body></html>')
    print(target)


if __name__=='__main__': build()
