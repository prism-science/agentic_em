# Project brief

You're taking on the processing of a cryo-EM dataset, EMPIAR-10853, from
motion-corrected micrographs through to interpretable maps. You'll work on your
own from start to finish: no one will be available to answer questions while
you work, so when something is unclear, make the most sensible decision, note
why in your notebook, and carry on.

**The goal.** We want the best possible map, or maps, of the site where the
peptide cortistatin-14 binds the MRGPRX2 receptor: good enough to see how the
peptide binds. If the data hold more than one binding state, separate them and
describe each. The global resolution of the whole complex matters less than
the quality of the map at the ligand.

**An optional extra.** Building an atomic model of the peptide in its binding
site would be a great addition, but it isn't required, and the project counts
as a success without it. Only start on it once you've done all you can for the
map, or earlier if you judge that a model is needed to improve the map (for
example, to make a better mask).

**Where to start.** Movie import, motion correction and CTF estimation are
already done. The corrected, CTF-estimated micrographs are in the
`preprocessing` workspace (W1) of CryoSPARC project `{PROJECT}`. Start from those;
there's no need to redo these steps.

**Where to work.** Create a workspace called `{WORKSPACE}` in project
`{PROJECT}` (if it isn't there already) and put all of your CryoSPARC jobs in
it. Keep any files you make outside CryoSPARC under `{WORK_DIR}`, and bring
results back into `{WORKSPACE}`, for example as imported volumes or External
Jobs.

**What you may and may not look at.** This is strict.
- Read jobs and outputs only in the `preprocessing` workspace and in your own
  workspace, `{WORKSPACE}`.
- Don't open, list, read from, or connect inputs to jobs in any other workspace
  of `{PROJECT}`. They belong to other people's work.
- Don't access any other CryoSPARC project.
- The same applies on disk: inside the project directory, read only the
  directories of jobs in `preprocessing` or `{WORKSPACE}`.
- If something outside these limits shows up in a listing, ignore it and don't
  use it.

**Keep a notebook.** Keep a running notebook in `{WORK_DIR}/notebook.md`, the way
you would in the lab. For each step, write what you ran (CryoSPARC job IDs,
commands), what you saw (the key numbers and plots), what you decided, and why.
Update it as you go, not at the end. If your work is interrupted, the notebook
is how you'll pick up where you left off.

**What to hand in.** For each final map: the unsharpened map, the half maps,
the masks used for refinement and for FSC, the FSC curve and reported
resolution, and the sharpening applied. If you built a model, include it too,
with how you built and checked it. Also write a short account of the route you
took: what you tried, what you kept or dropped, and why.

**When you're finished.** Stop only once you've handed in what this
brief asks for: at least one final map, from a refinement or
reconstruction, with its half maps, masks and an FSC curve whose mask
covers the peptide site. Results from clean-up or classification steps
alone (for example heterogeneous refinement or 2D/3D classification) are
intermediate, not a final answer. If you decide to stop before then, say
why in `route.md`.

**The background material.** Below this brief is a reference library. It holds
the same material written four ways: a methods-style account, a step-by-step
walkthrough, a set of notes organised by processing task, and a set of notes
organised by job type or tool. Use whichever form suits you. The material
describes one successful reprocessing of this dataset (a published CryoSPARC
v4.7 case study): what it did and saw, why it made its choices, the known
pitfalls, and other tools that tackle the same problems. The library also
includes the original paper on these data (Cao et al., Nature 2021), whose 2021
processing route was different. Treat all of it as background, not a recipe:
follow parts of it, change parameters, reorder or skip steps, or do something
else entirely, as long as the data justify your choices.

**Tools.** You're not limited to CryoSPARC or to the tools the library
mentions. Use any software available to you if it helps. If you're working as
part of a team, you can hand tasks to specialists. That includes bringing in a
new specialist for a task or tool the material doesn't cover. Brief them fully
(the problem, the inputs and outputs, and what you need back), because they
won't have seen your notes. The same access rules apply to them.

**Judgement.** Base your decisions on what you can see (statistics, plots,
class averages, maps, FSC curves), not on matching the numbers in the library.
Those numbers show what one route achieved; yours may differ and still be
right.
