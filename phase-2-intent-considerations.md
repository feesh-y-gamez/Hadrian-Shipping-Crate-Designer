# Phase 2 — intent considerations

Ideas held back from phase 1. Each one needs Maxine's decision before it moves into `intent.md`. Started in [Log #25](Planning_Build_LOG.md#entry-25).

## 1. Restraint of heavy parts (from [Q-11](Questions%20for%20Maxine.md#q-11))

Phase 1 rule: a packed part over `foam_only_max_kg` (15 kg) gets wooden blocking on four sides and a hold-down. Two of the three sample parts are over that limit. For phase 2, consider:

- **Tune the limit** by material or fragility, not mass alone (for example, a ground shaft vs a cast housing).
- **Parts over the box rating.** Today a part over `box_max_part_kg` (30 kg) fails (DES-17). Phase 2 could use a heavier box grade (500 lb double-wall, ≈ 64 kg), a wooden inner box, or direct crating on cradles.
- **Full compartments or saddles** for long or heavy parts (options A and E in [cost-considerations.md](cost-considerations.md); [Q-13](Questions%20for%20Maxine.md#q-13)).
- **Foam bearing check.** Compute the static load on the foam (kg per contact area) against the foam's rated range, and add blocking or thicker or denser foam when it is out of range.

## 2. Packaging materials

- Real supplier prices and stock box sizes ([Q-12](Questions%20for%20Maxine.md#q-12)). Snap boxes to stock sizes rather than custom-cut every box.
- Moulded or contoured foam (a non-goal in phase 1).
- VCI bags or rust inhibitor for long sea shipments.

## 3. Orders and packing

- Many orders, and consolidation across orders (already the phase 2 theme).
- Customer rules for which parts may share a crate (SPL-07).
- Shape-aware packing instead of bounding boxes ([Q-1](Questions%20for%20Maxine.md#q-1)).

## 4. Independent checker: strength and weight (from monitor log #133)

Maxine (#133): *"I'll let you finish this, but push off strength and weight until phase 2 ok ?"* In phase 1 the independent checker (DES-12, M7) re-checks DES-01 to DES-09, DES-17 and DES-18. For phase 2:

- **Strength (DES-10):** the checker's own beam formula and load shares, recomputed per member from the design's positions and masses, compared with the designer's strength checks.
- **Gross weight (DES-11):** the checker's own sum of parts, lumber (volume × density), fastener allowance and packaging, within 0.1 kg.

## Phase 1 TODOs carried into phase 2 (from the phase 1 requirements analysis, 2026-12-15)

Maxine (2026-12-15): *"do a full requirements analysis, whats done, what's not done, anything TODO: should go into the scratch plan we have for Phase 2."* Every item below comes from [phase1-requirements-analysis.md](phase1-requirements-analysis.md#todo-list), where each one has its evidence. The T-numbers link to it. Items already in sections 1–4 of this file are not repeated; they are referenced instead.

### Designer problems found in the analysis (P1 rows not fully done)

- **Small heavy crates get fork openings that are too narrow** (DES-08, [Q-40](Questions%20for%20Maxine.md#q-40), `design/structure.py:189-208`). One sample bracket alone or one housing alone cannot be designed: the checker rejects it. [T-01](phase1-requirements-analysis.md#t-01)
  - **Moved to phase 2 by Maxine** ([Q-47](Questions%20for%20Maxine.md#q-47), 2026-12-15): *"i want to stop implementing at this point"*. Her first choice, "2 skids, then grow", can't pass the checker as it stands. `check_forklift` (`checker/rules.py`, about line 356) wants **two** openings of at least 200 mm, one for each fork tine, and 2 skids leave one. DES-08 and spec §4.3 don't say "two"; only the checker does. Three ways to fix it, for phase 2:
    1. **Keep 3 skids and grow small crates with end foam** (the fix session's recommendation). The designer grows the crate until each tine has its own opening: 667 mm across the skids with 4x6 skids. The growth is exempt from DES-15(a), like the Q-18 lengthening. The checker doesn't change. One bracket's crate grows from 506 mm to 667 mm.
    2. **2 skids, and the checker accepts one opening of 200 mm or more.** Both tines would go into one 200 mm gap, which most forklifts can't do.
    3. **2 skids with one wider opening, sized by a new fork-spread config setting.** This needs new text in the requirements, the spec and the checker.
- **Small crates fail the foam check because of rounding** (DES-18, BLP-06, `design/designer.py:102` and `checker/rules.py:458`). Every crate with less than about 0.005 m³ of foam is rejected. This needs a new question. [T-02](phase1-requirements-analysis.md#t-02)
  - **Moved to phase 2** ([Q-47](Questions%20for%20Maxine.md#q-47)). The one-line fix is to store the foam volume unrounded and round it only on display. It is written but not committed, in `../hadrian-q47` (branch `fix/q47-small-orders`).
- **A 2.4 m, 28 kg part cannot be crated** (DES-10, [Q-29](Questions%20for%20Maxine.md#q-29), fixture `tests/fixtures/good/long`). Its side blocking is too weak with the placeholder ratings. [T-03](phase1-requirements-analysis.md#t-03)

### Tests to strengthen

- DEP-02 real "local only" and port check. [T-04](phase1-requirements-analysis.md#t-04)
- DEP-03 tag on the end-to-end test. [T-05](phase1-requirements-analysis.md#t-05)
- NFR-01 tag on the right test. [T-06](phase1-requirements-analysis.md#t-06)
- BLP-06 volume check into the test suite. [T-07](phase1-requirements-analysis.md#t-07)
- CFG-01 stray tags removed, and the number scan widened. [T-08](phase1-requirements-analysis.md#t-08)
- ORD-10 and BLP-15 "same result" comparisons. [T-09](phase1-requirements-analysis.md#t-09)
- DES-14 ten runs of the sample, and one stale test name. [T-10](phase1-requirements-analysis.md#t-10)
- SPL-05 fixture with both surcharges. [T-11](phase1-requirements-analysis.md#t-11)
- NFR-04 design and check every good fixture. [T-12](phase1-requirements-analysis.md#t-12)
- DEP-04 configuration state of the health check. [T-13](phase1-requirements-analysis.md#t-13)
- UI-05 size and weight compared with the blueprint. [T-14](phase1-requirements-analysis.md#t-14)
- Q-26 M1/M2 tests (leave as for M7, unless Maxine wants them folded). [T-15](phase1-requirements-analysis.md#t-15)

### Demos still owed (phase 1 closure)

- Setup from the README on a clean checkout (DEP-01, NFR-08, [Q-4](Questions%20for%20Maxine.md#q-4)). [T-16](phase1-requirements-analysis.md#t-16)
- One-click walk-through in a browser (ORD-02, UI-06, UI-09). [T-17](phase1-requirements-analysis.md#t-17)
- Chrome, Safari and Firefox (UI-10). [T-18](phase1-requirements-analysis.md#t-18)
- Print to PDF on US Letter and A4 (BLP-01, [Q-5](Questions%20for%20Maxine.md#q-5)). [T-19](phase1-requirements-analysis.md#t-19)
- A reviewer follows the assembly steps (BLP-08). [T-20](phase1-requirements-analysis.md#t-20)
- The M12 demo of a real blueprint (plan.md ticks M12, but the demo in its "Done when" has not happened). [T-21](phase1-requirements-analysis.md#t-21)

### Decisions waiting on open questions

- Crate weight limit: today one 1,011 kg crate is chosen (DES-16, SPL-03, [Q-42](Questions%20for%20Maxine.md#q-42)). [T-22](phase1-requirements-analysis.md#t-22)
- Confirm the clearance wording (DES-04, [Q-2](Questions%20for%20Maxine.md#q-2)). [T-23](phase1-requirements-analysis.md#t-23)
- Confirm `material` required and density unused (ORD-03, [Q-3](Questions%20for%20Maxine.md#q-3)). [T-24](phase1-requirements-analysis.md#t-24)
- Blocking for heavy boxes inside a group (DES-07, [Q-16](Questions%20for%20Maxine.md#q-16)). [T-25](phase1-requirements-analysis.md#t-25)
- Hold-downs that need more than the 25 mm foam room (DES-07, [Q-27](Questions%20for%20Maxine.md#q-27), Q-31 #3). [T-26](phase1-requirements-analysis.md#t-26)
- Real skid and fork spacing (DES-10, [Q-28](Questions%20for%20Maxine.md#q-28), Q-31 #2). [T-27](phase1-requirements-analysis.md#t-27)
- Test `/orders/<id>` in a fresh session when MUL-03 is built (NFR-09, [Q-46](Questions%20for%20Maxine.md#q-46)). [T-28](phase1-requirements-analysis.md#t-28)
- A cent across cost rows (CST-07, [Q-30](Questions%20for%20Maxine.md#q-30)), and the ranged cut-list labels in the design data (BLP-05, [Q-44](Questions%20for%20Maxine.md#q-44)). [T-29](phase1-requirements-analysis.md#t-29)
- Real values for every placeholder: cost rates, lumber strength ratings, the 23 kg lift, the 15 kg blocking limit, the 30 s target (requirements Appendix C, [Q-29](Questions%20for%20Maxine.md#q-29), Q-31 #1). Packaging prices are already in [section 2](#2-packaging-materials) (Q-12). [T-30](phase1-requirements-analysis.md#t-30)
- Foam blocks limited to stock plank sizes (Q-31 #4). [T-31](phase1-requirements-analysis.md#t-31)
- Speed for big orders and batches: the sample now takes about 5–8 s (UI-08, MUL-09, Q-31 #5). [T-32](phase1-requirements-analysis.md#t-32)
- An "approve" action (intent, [Q-8](Questions%20for%20Maxine.md#q-8)). [T-33](phase1-requirements-analysis.md#t-33)
- Mark [Q-31](Questions%20for%20Maxine.md#q-31) answered: Maxine's request of 2026-12-15 puts its five items here. [T-34](phase1-requirements-analysis.md#t-34)

### Clean-up in the code

- The "prototype" tag in the page header (`web/templates/index.html:10`). [T-35](phase1-requirements-analysis.md#t-35)
- Plain-language checker messages that name the part (UI-07, `pipeline.py:44-53`). [T-36](phase1-requirements-analysis.md#t-36)
- The dormant PROTOTYPE banner code (`blueprint/renderer.py:353`, `blueprint.html.j2:38`, `design/designer.py:25-27`). [T-37](phase1-requirements-analysis.md#t-37)
- The prototype `rows`/`cols` fields, now used only by tests (`design/packer.py:60-61, 83-89`). [T-38](phase1-requirements-analysis.md#t-38)
- An out-of-date docstring (`model/design.py:3-5`). [T-39](phase1-requirements-analysis.md#t-39)
- "1 crates" on the page and the blueprint: use the singular (UI-05, from the M12 demo). [T-45](phase1-requirements-analysis.md#t-45)
- The plan view draws all tiers on top of each other in a crate with several tiers; give each tier its own view (BLP-04, from the M12 demo). [T-46](phase1-requirements-analysis.md#t-46)
- **New, from the test plan validation (2026-12-15):** the blueprint's assembly step for the second intermediate deck names the wrong support cleats: it says "Nail the support cleats C1–C4, I1, I2" where it should say C3, C4 (BLP-08, `blueprint/`). T-47
- **New, from the test plan validation (2026-12-15):** some log durations carry float noise (`"duration_ms": 1.6999999999999993`); round them when they are logged (NFR-05). T-48
- The checker's own strength and weight re-checks (`checker/rules.py:8-11`): see [section 4](#4-independent-checker-strength-and-weight-from-monitor-log-133). [T-40](phase1-requirements-analysis.md#t-40)

### Not built yet (F and P2 rows, later phases)

- A container image (DEP-07, F). [T-41](phase1-requirements-analysis.md#t-41)
- Many orders, MUL-01 to MUL-09 (`orders_dir` is already in the config but unused): the theme of [section 3](#3-orders-and-packing). [T-42](phase1-requirements-analysis.md#t-42)
- The cost alert threshold (intent "Deferred to phase 2", CST-10). [T-43](phase1-requirements-analysis.md#t-43)
- Later-phase direction from requirements §13: API intake, cloud hosting and accounts, build-team accept and flag, text and email alerts, delivery beyond local files, other blueprint formats (including the three sample formats). Customer parts-per-package is already in [section 3](#3-orders-and-packing). [T-44](phase1-requirements-analysis.md#t-44)
