from chimerax.core.commands import run
m=run(session,'open eval_rep1/ref/7S8L.cif')[0]
for ch in m.chains:
    rs=[r for r in ch.existing_residues]
    print('CH', ch.chain_id, ch.description[:50], len(rs), rs[0].number, rs[-1].number, ''.join(r.one_letter_code or 'X' for r in rs)[:60])
run(session,'select /A :<5 & /R')
sel=sorted({(r.number,r.name) for r in session.selection.items('residues')[0]} if False else set())
from chimerax.atomic import selected_residues
rs=selected_residues(session)
print('POCKET', len(rs), ' '.join(f'{r.name}{r.number}' for r in sorted(rs,key=lambda r:r.number)))
lig=[r for r in m.residues if r.chain_id=='A']
print('LIG', ' '.join(f'{r.name}{r.number}:{r.num_atoms}' for r in lig))
