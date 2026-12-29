# Brain Tumor Segmentation Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Reproduce segmentation claims and compare architectures under a patient-wise, leakage-controlled protocol.

## Planned metrics
Report Dice and IoU per BraTS region (WT, TC, ET), plus sensitivity/recall, specificity, precision, inference time, peak GPU memory, parameter count, and checkpoint size. State aggregation method and treatment of empty masks.

## Protocol requirements
- Split by patient, never by slice or patch across train/validation/test.
- Fit all data-dependent preprocessing using training data only.
- Use fixed patient lists and deterministic evaluation preprocessing.
- Evaluate full volumes or document the exact patch aggregation procedure.
- Record modality availability and handling of missing modalities.

## Results
Historical figures are unverified until the exact checkpoint, split, and evaluation code are inspected and rerun.
