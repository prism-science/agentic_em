# 2D Classification

- For template generation the case study ran CryoSPARC 2D Classification on the blob picks with 100 classes, maximum resolution 12 Å, initial classification uncertainty factor 1, circular mask 160 Å (outer 180 Å) and zero-pad factor 1.
- A 12 Å maximum resolution is enough to tell particles from junk and separate views, and with a zero-pad factor of 1 makes 2D classification faster. A circular mask keeps class averages centred, which helps when they are used as templates.
- In CryoSPARC 2D classification, a low initial classification uncertainty factor (such as 1) tends to produce more distinct junk classes and suits stacks containing mostly one particle type; a higher value (5–10) helps separate views when the stack contains very little junk.
- Good 2D classes of this complex show an ovoid micelle with an asymmetric protein domain (G protein + scFv16) protruding from one side. Top views show the micelle as a distorted ellipse with little visible protrusion; they are real and rare. Classes showing the G protein and scFv16 without a receptor or micelle are dissociated complexes.
- Views need not be equally represented, but a selection must stay diverse enough to support a reliable 3D reconstruction. 2D class selection is one of the places rare views are lost, which is a reason to do the bulk of junk removal in 3D instead.
