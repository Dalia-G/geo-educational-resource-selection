"""New Figure 3 (revision round 2): distribution of the 62 malformed outputs of Study 1 by resource block, query formulation, and condition."""
import csv, collections, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
plt.rcParams.update({'font.family': 'Liberation Sans', 'font.size': 9, 'savefig.dpi': 400})
rows = list(csv.DictReader(open('analysis_r2/study1_request_level_r2.csv')))
qs = {r['query_id']: r for r in csv.DictReader(open('plan/main_study_query_set.csv', encoding='utf-8-sig'))}
C = ['baseline', 'entity_structure_geo', 'faq_geo', 'full_geo']; CL = ['Baseline', 'Entity', 'FAQ', 'Full']
F = ['T', 'L', 'A']; FL = {'T': 'Topic', 'L': 'Learner', 'A': 'Task'}
cnt = collections.Counter((r['query_id'], r['condition']) for r in rows if r['strict_valid'] == '0')
blocks = [f'DOC_{i:03d}' for i in range(1, 19)]
M = np.array([[cnt[(f'Q{int(b[4:]):03d}_{f}', c)] for f in F for c in C] for b in blocks])
fig = plt.figure(figsize=(7.2, 6.0)); gs = fig.add_gridspec(1, 2, width_ratios=[12, 1.6], wspace=0.05)
ax = fig.add_subplot(gs[0]); cmap = ListedColormap(['#F4F2EE', '#E9A9C6', '#C2417E', '#7A1449']); norm = BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4)
ax.imshow(M, cmap=cmap, norm=norm, aspect='auto')
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        if M[i, j]: ax.text(j, i, str(M[i, j]), ha='center', va='center', fontsize=7.5, color='white' if M[i, j] >= 2 else '#28251D')
ax.set_xticks(range(12), CL * 3, rotation=90, fontsize=7.5)
for k, f in enumerate(F): ax.text(4 * k + 1.5, -1.3, FL[f] + ' query', ha='center', fontsize=8.5, fontweight='bold')
for x in (3.5, 7.5): ax.axvline(x, color='#28251D', lw=1.2)
ax.set_xticks(np.arange(-.5, 12, 1), minor=True); ax.set_yticks(np.arange(-.5, 18, 1), minor=True); ax.grid(which='minor', color='white', lw=0.8); ax.tick_params(which='minor', length=0)
ax.set_yticks(range(18), [f'Block {i} ({b})' for i, b in enumerate(blocks, 1)], fontsize=7.5)
ax.set_ylim(17.5, -2)
for s in ax.spines.values(): s.set_visible(False)
a2 = fig.add_subplot(gs[1], sharey=ax); tot = M.sum(1); a2.barh(range(18), tot, color='#01696F', height=.7)
for i, t in enumerate(tot): a2.text(t + .3, i, str(t), va='center', fontsize=7.5)
a2.set_xlim(0, 14); a2.set_xticks([]); a2.tick_params(axis='y', left=False, labelleft=False, length=0)
plt.setp(a2.get_yticklabels(), visible=False)
for s in a2.spines.values(): s.set_visible(False)
a2.text(7, -1.3, 'Total', ha='center', fontsize=8.5, fontweight='bold')
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=cmap(k), label=l) for k, l in enumerate(['0', '1', '2', '3'])], title='Malformed outputs (of 3 repetitions)', ncol=4, frameon=False, loc='lower center', bbox_to_anchor=(0.45, 0.0), fontsize=8, title_fontsize=8)
fig.subplots_adjust(left=0.2, right=0.97, top=0.93, bottom=0.19)
fig.savefig('analysis_r2/fig/figure3_malformed_by_block.png'); print(M.sum(), M.sum(0))
