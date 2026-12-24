# Masks and resolution assessment

- CryoSPARC refinements auto-tighten the FSC mask and auto-sharpen with a global B-factor. Both are worth inspecting, since either may need adjusting, especially for local refinements.
- The auto-tightened FSC mask is the `mask_fsc_auto` in the Refined Volume outputs, not the Outputs Group mask (the last-iteration mask before tightening). Viewing it at threshold 1 shows the binarisation contour; its soft edge extends to about threshold 0.
- A sudden dip in the corrected FSC curve relative to the tight curve suggests density outside the mask. For local refinements this is common and expected, because the mask inevitably cuts through surrounding density.
- Local resolution estimation (CryoSPARC Local Resolution Estimation, or blocres/ResMap) shows how resolution varies across a map and is a more honest summary than a global number for a map whose region of interest is weaker than its core. Map–model FSC and Q-scores assess agreement with a model.
