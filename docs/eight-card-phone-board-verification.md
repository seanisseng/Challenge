# Eight challenge cards on phones — 2026-11-30

An eight-card board now uses three flexible rows and a smaller draw-deck rail
below 1024px. Cards retain their titles, tier stamps, submission status and
location. Tapping any card opens the full challenge sheet.

## Verification

- RED: both new eight-card Chromium cases failed the no-scroll assertion
  before the layout change (390×844 and 375×667).
- GREEN: 14 mobile overview/safe-area checks passed across Chromium and WebKit,
  including six-, eight- and ten-card boards. Each eight-card case taps all
  eight cards, checks the detail sheet, and verifies the board remains unscrolled.
- Two additional safe-area/live board-size checks passed (eight → six → eight).
- Screenshots for eight-card boards were inspected in both engines; saved under
  `frontend/artifacts/compact-board-*-8*.png`.
- `npm test`: 50 passed. `npm run build`: passed, including TypeScript checking.
- `git diff --check`: passed. No deployment was performed.

The verified no-scroll sizes are 375×667 and 390×844, plus 390×844 with
47px/34px safe-area insets. The layout preserves a 140px minimum card height;
shorter viewports or enlarged browser text can still require scrolling.
Browser emulation does not replace testing on physical phones. No numeric
coverage measurement or screenshot baseline comparison was performed.
