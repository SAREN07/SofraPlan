# Final submission and verification

## Recorded evidence

- Application implementation merged through PR #33, commit c391fa8757fe1201746fa2b2f5e5523b4eac85ca.
- Developer-reported backend regression: 587 passed, zero failures or skips (SP-28).
- Developer-reported frontend lint and production build passed after final visual changes.
- Developer-reported local meal generation, replacement and grocery retrieval succeeded.
- Seven photographs and seven attribution records; remaining recipes use illustrations.

These results do not constitute independent acceptance or a fresh test run.

## Final demonstration (SP-31 / acceptance evidence)

Record actual outcomes and screenshots before submission. Do not mark unperformed checks as passed.

- [ ] Start both servers from a stopped state and open Home.
- [ ] Browse catalogue and recipe details; verify dietary filtering and photograph credits.
- [ ] Generate five dinners for two people with a TRY 1500 budget.
- [ ] Verify dinner count, dietary eligibility and budget summary.
- [ ] Add a known ingredient to pantry; compare grocery quantities and costs before and after.
- [ ] Verify weekly and grocery totals agree for the same plan and pantry state.
- [ ] Replace one dinner; verify other meals remain unchanged and totals recalculate.
- [ ] Try invalid input or an infeasible budget; verify useful feedback and preserved plan.
- [ ] Refresh and restart servers; verify saved pantry and active plan persist.
- [ ] Check desktop and mobile navigation (1440px and 390px).
- [ ] Record team acceptance and confirm original course proposal alignment.

## Submission package

- Repository: https://github.com/SAREN07/SofraPlan
- Source archive: GitHub Code > Download ZIP, or git archive of the final main commit.
- Include the required course report, screenshots/demo and any instructor-required forms separately.
- Confirm repository access for the instructor; do not make a private repository public without team approval.
- Do not include database passwords, .env files, virtual environments, node_modules or local downloader scripts.
- A public deployment is not part of the documented MVP scope; confirm whether the instructor separately requires one.

The Windows launcher is a convenience script and must be tested on the target computer. Manual startup is documented in the root README.
