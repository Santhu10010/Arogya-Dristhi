# Arogya Dristhi — UI Design System

**Authority:** This document is the binding UI specification for Arogya Dristhi. Read it with [PRD.md](PRD.md); the PRD defines product behavior and this file defines its visual and interaction design. If a UI detail is not specified here, use the existing tokens and patterns below. Do not introduce additional colors, font families, type styles, or one-off component treatments.

**Product context:** Plain-language health-awareness prototype for everyday people, with optional technical documentation for academic evaluators. It is educational, not diagnostic. Cardiovascular, diabetes, and lifestyle are separate modules. No combined health score. A lifestyle prediction remains unavailable until its target and dataset pass the PRD evidence gate.

## 1. Brand feel

Arogya Dristhi should feel:

- **Calm and trustworthy:** composed, spacious interfaces that avoid alarmist or clinical-authority cues.
- **Clear and evidence-led:** labels, units, model status, limitations, and data provenance are visible and written in plain language.
- **Approachable and capable:** easy for an individual to use, with deeper model and evaluation detail available to academic evaluators.

## 2. Design principles

1. **Clarity before persuasion.** Show what a model estimates, what inputs it used, and what it cannot establish. Never present model output as a diagnosis or treatment instruction.
2. **Evidence is part of the interface.** Give every active module a visible status and a direct path to its target, dataset, evaluation, and limitations. Distinguish a score from a calibrated probability.
3. **One consistent system, separate models.** Keep the same navigation and interaction patterns across domains while labeling each module and its evidence independently. Never imply a shared score or interchangeable inputs.

## 3. Foundations

### 3.1 Color tokens

Use only the colors listed in this section. Do not add domain-specific hues, gradients, tinted colors, or arbitrary chart colors. The same semantic token must keep the same meaning in both themes. For dividers and focus rings with alpha, use the named token with the specified opacity; do not create a new color value.

| Token | Light mode | Dark mode | Use |
|---|---|---|---|
| Primary | #176B67 | #5CC7BA | Main actions, links, selected navigation, focus accent |
| Secondary | #425466 | #B8C7D6 | Supporting actions, secondary emphasis, muted chart series |
| Background | #F4F7F8 | #10191D | App canvas and page background |
| Surface | #FFFFFF | #18252B | Cards, input fields, menus, modals, table body |
| Text | #18252B | #ECF2F3 | Primary text, headings, icons when decorative |
| Success | #176B4D | #70D6A7 | Confirmed, complete, valid states |
| Warning | #8A5A00 | #F2C46D | Caution, in-progress, unsupported/needs review states |
| Error | #B42332 | #FF7B86 | Invalid input, blocking errors, destructive confirmation |

**Application rules:**

- Body text uses Text on Background or Surface. Surface text uses Text. Never use Primary, Secondary, Success, Warning, or Error as long-form text unless the contrast has been verified for that theme; use Text for normal copy.
- Buttons use Primary as their filled background and the corresponding theme's Background as their label where contrast is sufficient; otherwise use Text. The label must meet WCAG AA.
- Status blocks use the status token for the icon/left border and a 10% opacity overlay of the same token for the background. Their message uses Text.
- Borders and separators use Text at 14% opacity in light mode and 20% in dark mode. Disabled content uses Text at 40% opacity. Do not use opacity to make required text fail contrast.
- Shadows use Text at 10% opacity in light mode and 30% in dark mode. No colored shadows.
- Charts use Primary, Secondary, Success, Warning, and Error only. Series must also differ by direct labels, shapes, or patterns so meaning is not color-only. Do not add colors for additional series; use line/marker variation and small multiples.
- Lifestyle “in progress” uses Warning and plain-language status. Do not use Error styling for a planned evidence gate.

### 3.2 Typography

Use the following system font stacks only; do not load remote fonts or introduce a product-specific typeface.

- **UI and body:** Inter, Segoe UI, Arial, sans-serif (fallback stack; use installed fonts only).
- **Numbers/data:** Inter, Segoe UI, Arial, sans-serif with tabular numerals enabled where supported.
- **Code/technical identifiers:** ui-monospace, Cascadia Code, Consolas, monospace, only for model versions, feature keys, or code-like values.

| Style | Size | Weight | Line height | Use |
|---|---:|---:|---:|---|
| Display | 36 px / 2.25 rem | 700 | 1.15 | Home page title, one per page |
| H1 | 30 px / 1.875 rem | 700 | 1.2 | Primary page heading |
| H2 | 24 px / 1.5 rem | 700 | 1.25 | Page section heading |
| H3 | 20 px / 1.25 rem | 600 | 1.3 | Card or subsection heading |
| H4 | 18 px / 1.125 rem | 600 | 1.35 | Compact subsection heading |
| Body large | 18 px / 1.125 rem | 400 | 1.55 | Introductory text and key notices |
| Body | 16 px / 1 rem | 400 | 1.5 | Default copy, controls, table cells |
| Body strong | 16 px / 1 rem | 600 | 1.5 | Emphasis, labels in summaries |
| Small | 14 px / 0.875 rem | 400 | 1.45 | Helper text, captions, metadata |
| Micro | 12 px / 0.75 rem | 600 | 1.4 | Compact badges only; never essential instructions |

Do not use text below 12 px. Keep paragraph measure to 70 characters where practical. Use sentence case. Do not communicate meaning through uppercase styling alone.

### 3.3 Spacing, sizing, shape, elevation

**Spacing scale:** 4, 8, 12, 16, 24, 32, 40, 48, 64, 80 px. Use these values and multiples only. Default content gap is 24 px; compact form-field gap is 16 px; related label/help text gap is 4 px.

**Control heights:** small 36 px (compact table actions only), standard 44 px, large 48 px. Interactive targets must be at least 44 by 44 px unless a compact control is inside a keyboard-accessible table and an equivalent full-size action is provided.

**Border radius:** 6 px for inputs and compact controls; 10 px for cards and buttons; 16 px for large panels; 999 px for status pills only. Use a 1 px border by default. Avoid excessive pill-shaped UI.

**Shadows:**

- Level 0: none; standard inputs, table rows, cards at rest.
- Level 1: 0 1px 3px Text at 10% (light) / 30% (dark); popovers and hovered cards.
- Level 2: 0 8px 24px Text at 10% (light) / 30% (dark); modal only.
- Respect reduced-motion preference. No animated shadow transitions.

### 3.4 Responsive breakpoints

| Name | Width | Layout behavior |
|---|---:|---|
| Small | 0–599 px | Single column; compact header; navigation becomes menu; tables become labeled stacked rows or horizontal scroll with an accessible caption; cards full width |
| Medium | 600–899 px | One or two columns as content permits; forms remain one column unless paired short fields fit comfortably |
| Large | 900–1199 px | Desktop header/navigation; main content max width 1120 px; two-column overview and result layouts |
| Wide | 1200 px and above | Main content max width 1400 px; use whitespace, do not widen text measure; three-column domain cards allowed |

At all sizes, preserve logical reading order. Never hide critical warnings, limitations, labels, or result context to fit a viewport.

## 4. Iconography and data visualization

- Use one consistent line-icon family already available in the app; do not mix icon styles. If none is available, use text labels and simple shapes rather than adding a new font or icon color.
- Decorative icons are hidden from assistive technology. Meaningful icons always have visible text labels or accessible names.
- Charts use the approved palette only, include titles and plain-language summaries, label axes and units, and provide an equivalent text/table summary.
- Explanation visuals must name the feature, direction, and scope. Avoid causal arrows, “why you are at risk” language, or medical imagery that implies diagnosis.

## 5. Shared application shell and page layouts

### 5.1 Navigation / shell

- **Desktop:** header height 64 px; product name/wordmark on the left, primary navigation in the center/left, theme choice and About on the right. Primary destinations: Home, Cardiovascular, Diabetes, Lifestyle, About this model (available within each active module). Avoid duplicate navigation labels.
- **Small screens:** 56 px header with product name and a 44 px menu button. Menu opens a keyboard-operable navigation panel with the same links and current-page indication.
- Current destination is marked with Primary text and a 3 px Primary underline/left marker, plus aria-current=page; do not rely on color alone.
- A persistent footer contains the educational/research disclaimer and links to Privacy/data handling and model information. On mobile it follows content, not a fixed overlay.
- Use Streamlit's sidebar only if it implements this same hierarchy and keyboard behavior; do not expose default widgets with conflicting visual styles.

### 5.2 Screen: Home / domain selection

1. Header and shell navigation.
2. Intro block: Arogya Dristhi name, one-sentence purpose, and clear “Health-awareness information — not a diagnosis” notice.
3. Three domain cards in a responsive grid: cardiovascular, diabetes, lifestyle. Each card has a short description, model availability/status, intended population summary, and one action.
4. Lifestyle card uses the Warning status pill “Research definition in progress” until its target/data/evaluation gate passes. Its action leads to the explanation of the gate, not to a prediction form.
5. “How estimates work” strip: separate models; user-confirmed inputs; feature explanations describe model behavior.
6. Footer with data handling and model-information links.

### 5.3 Screen: Domain overview / pre-entry information

1. Breadcrumb back to Home; domain title and status.
2. Plain-language target and supported population card, followed by supported input summary and required units.
3. Concise “What this can and cannot tell you” panel with non-diagnostic wording.
4. Dataset/model evidence summary with link to full “About this model.”
5. Primary action “Enter information” only when the module is active and passes its evidence gate. For a gated module, show the in-progress explanation and no prediction CTA.

### 5.4 Screen: Manual input form

1. Domain heading, target summary, and progress steps: “Choose input method → Enter/review values → Estimate.”
2. Input-method selector: “Enter manually” and “Upload a supported report.”
3. Form fields grouped under meaningful section headings from the module contract. Each field has visible label, unit, required/optional status, accepted range, and helper copy as needed.
4. Place inline field errors next to the field and a concise error summary at the top when submission fails.
5. Persistent but non-sticky privacy note that input values are not retained beyond the active workflow by default.
6. Actions: “Review information” (primary) and “Clear form” (secondary, with confirmation if populated). Do not label the submit action “Diagnose.”

### 5.5 Screen: Diagnostic report upload

1. Domain heading and the same progress steps.
2. Supported file types, supported report template(s), size limit (when set), and privacy handling appear before file selection.
3. Large drop zone with a standard “Choose file” button; provide an equivalent keyboard-accessible file picker.
4. While processing, show a determinate progress indicator when possible, otherwise an indeterminate progress bar with “Reading supported fields…” and a cancel action.
5. Upload success proceeds to the value-review screen; it does not immediately run prediction.
6. Unsupported format, unreadable report, extraction failure, or uncertain unit produces an inline Error block and a route back to manual entry. Do not display guessed values.

### 5.6 Screen: Extracted value review and confirmation

1. Heading: “Review values from your report.” State that extracted values are candidates and must be checked.
2. Table/list columns: field, extracted value, unit, review status, edit action. On narrow screens use stacked labeled rows.
3. Each value is editable. Uncertain/unsupported/missing values remain blank and show a Warning status such as “Please enter or confirm.”
4. Require a separate confirmation checkbox/affirmation before enabling “Use confirmed values.” Do not pre-check it.
5. Actions: “Use confirmed values” (primary), “Enter remaining values manually” (secondary), “Remove report” (tertiary/destructive confirmation).
6. Show a privacy note that the report is not retained after the active workflow by default.

### 5.7 Screen: Pre-prediction review

1. Heading “Review before estimating.” State the exact target and model module.
2. Read-only summary of every value that will be used, with edit links back to manual form/report review.
3. Model status/version and supported population in a compact evidence card.
4. Non-diagnostic notice in a Warning-styled informational panel using Warning token, not Error.
5. Primary action “Generate estimate”; secondary action “Edit information.” Show loading state and prevent duplicate submission.

### 5.8 Screen: Estimate results

1. Result heading names the target in plain language. Show class/score/probability using the exact terminology approved by the model contract. Never title the result “Diagnosis.”
2. Result summary card: clearly labelled score, target, and short interpretation boundary. Technical model version/date details belong in the optional technical-information view. A probability appears only when calibration has been evaluated and documented.
3. Explanation section: ordered feature contributions with direction and plain-language description; method/scope label; note that this describes model behavior, not cause.
4. “Values used” disclosure as a table/list with units and edit/re-run action.
5. “What this model can’t tell you” panel and direct link to About this model.
6. Persistent non-diagnostic notice; no treatment advice, recommended medication, or urgency determination.
7. Error/unsupported-state result uses an explanatory message and a route to correct input; never fabricate a fallback result.

### 5.9 Screen: About this model / evaluator details

1. Domain title, model status, version and update date.
2. Sections in this order: intended use and target; eligible population; dataset provenance/cohort; features and preprocessing; train/validation/test design; selected model and threshold; measured metrics; calibration/uncertainty; explanation method; subgroup evidence (or explicit unavailability); limitations; reproduction information.
3. Use tables for metrics and feature definitions. Identify Arogya Dristhi's measured results separately from literature-reported results.
4. Provide an anchored contents list on desktop and collapsible section navigation on mobile. Keep the page readable if no external validation or subgroup evidence exists: state “Not evaluated” / “Not available,” not blank placeholders.

### 5.10 Screen: Lifestyle evidence-gate / in-progress state

This is the lifestyle destination until it passes the PRD gate. Explain that the team is defining a standalone outcome and sourcing suitable labeled data. State that no numeric lifestyle estimate is available. Show the evidence needed to enable the module and link to general model information. Do not show fake sample scores, a disabled numeric risk gauge, or a hand-authored substitute prediction.

### 5.11 Screen-level global states

- **Loading:** retain page structure; show progress text and disable only the action that would duplicate the operation.
- **Empty:** explain what belongs here and provide the next valid action. Never imply failure if the module is intentionally gated.
- **Error:** state what happened, which field/file/action is affected, and the recovery action. Preserve valid user-entered data where safe.
- **Session reset:** if temporary inputs are cleared, state that they are gone and offer a clear restart path.
- **No model artifact:** mark module unavailable and show a plain-language reason; do not render a placeholder output.

## 6. Component specifications

For each component, default, hover, focus, disabled, loading, and error refer to visual and behavioral states. Use only the approved color tokens. Hover is never the sole indicator of an action. Disabled controls remain readable and have a nearby explanation when the reason is not obvious.

### 6.1 Buttons

**Anatomy:** 44 px standard height, 16 px horizontal padding, 10 px radius, Body strong label, optional leading icon with 8 px gap. Variants: Primary (filled Primary), Secondary (Surface with 1 px token-derived border), Tertiary (text action), Destructive (Error treatment only for actual destructive actions such as removing a report).

| State | Specification |
|---|---|
| Default | Primary fill/contrasting label; secondary Surface/border/Text; tertiary transparent/Text; destructive Error fill/contrasting label. |
| Hover | Slightly darken/lighten the same token by using its theme counterpart only if defined; otherwise add Level 1 shadow and underline tertiary text. No new color values. |
| Focus | 3 px Primary outline with 2 px offset; visible on every background. |
| Disabled | No hover; Text at 40% opacity with a Text-at-14% border; cursor/semantics disabled; nearby reason if eligibility is not self-evident. |
| Loading | Preserve width and label context; show an accessible spinner in Text/contrasting label color and change label to an action-specific progress phrase. aria-busy=true; prevent duplicate activation. |
| Error | Button itself does not turn into an error message. Keep its normal variant and show an associated Error block; preserve focus and allow correction/retry. |

### 6.2 Inputs (text, number, select, checkbox, radio, file)

**Anatomy:** visible label above control; optional/required indicator; 44 px minimum height; 6 px radius; 1 px border; helper/error text immediately below. Units are visible in the label or as an adjacent non-editable suffix, never communicated by placeholder alone.

| State | Specification |
|---|---|
| Default | Surface fill, Text value/label, token-derived border, visible helper and unit. Placeholder uses Text at 60% opacity and is supplementary only. |
| Hover | Border becomes Secondary; value and surface remain unchanged. |
| Focus | 3 px Primary ring with 2 px offset plus Primary border; label remains visible. Focus ring must not be clipped. |
| Disabled | Background token remains Surface; text/border use 40% opacity; disabled exposed to assistive technology; explain the gating reason nearby. |
| Loading | Input is temporarily read-only only when parsing/submitting; show progress status outside the field and preserve the current value. File picker uses explicit busy text. |
| Error | Error border and Error icon plus inline message; associate using aria-describedby; message states how to fix it. Also show error summary after failed form submit. |

Additional input behavior: keyboard operable; selects use native semantics; checkboxes/radios have at least 24 px visual controls and 44 px hit areas; file upload supports keyboard picker and drag/drop; do not use color alone to mark required, selected, confirmed, or invalid.

### 6.3 Cards

**Anatomy:** Surface, 1 px token-derived border, 10 px radius, 24 px padding (16 px on small screens), H3 title, content, optional status and action.

| State | Specification |
|---|---|
| Default | Surface, border, no shadow. |
| Hover | Only if the whole card is interactive: Level 1 shadow and Secondary border; indicate action in text. Non-interactive cards do not change. |
| Focus | If interactive, 3 px Primary ring with 2 px offset; focus target is the link/button, not an invisible whole-card element. |
| Disabled | Surface with 40% content opacity only for truly unavailable actions; retain readable explanation and show module status. Prefer a non-interactive “in progress” card over a disabled card. |
| Loading | Keep card geometry, show textual status and a reserved progress region; do not use shimmer-only loading. |
| Error | Use Error icon/left border and inline Text message; keep the card's title and recovery action visible. |

### 6.4 Modals / dialogs

Use dialogs only for destructive confirmation, such as removing an uploaded report or clearing a populated form. Do not use a modal for essential model limitations or ordinary input errors.

| State | Specification |
|---|---|
| Default | Surface panel, Level 2 shadow, 16 px radius, max width 560 px, 24 px padding; backdrop uses Background at 70% opacity. Clear title, short consequence, Cancel and confirm actions. |
| Hover | Buttons follow button states; dialog surface does not change. |
| Focus | On open, move focus into dialog; trap focus; Escape closes if safe; on close return focus to invoker. 3 px Primary ring. |
| Disabled | Do not disable dialog dismissal. Disable only a confirm action while its required operation is unavailable and explain why. |
| Loading | Keep dialog open, disable duplicate confirm, show progress label and aria-busy. Allow safe cancellation if operation permits. |
| Error | Keep dialog open, announce Error message, preserve entered confirmation, show a recovery action. |

### 6.5 Navbar / navigation

| State | Specification |
|---|---|
| Default | Background or Surface header; Text labels; 44 px minimum link/button targets. |
| Hover | Secondary underline or token-derived border emphasis; no layout shift. |
| Focus | 3 px Primary outline with 2 px offset. Keyboard order follows visual order. |
| Disabled | Do not show links to unavailable prediction screens as active links. If a destination is gated, link to its explanatory in-progress page. |
| Loading | Navigation remains available during model work; only relevant duplicate action is busy. If page navigation must wait, announce why. |
| Error | Route errors appear in page content with recovery; navigation remains operable. Current page uses aria-current and a non-color marker. |

### 6.6 Tables and data lists

| State | Specification |
|---|---|
| Default | Surface body, Text labels/values, 1 px token-derived row separators; header has Surface fill and Body strong text. Caption and units are visible. |
| Hover | Row highlight uses Text at 4% opacity only for interactive rows; do not suggest non-interactive rows are clickable. |
| Focus | Cell actions and row links use standard 3 px Primary focus ring; arrow/tab navigation is documented and predictable. |
| Disabled | Disabled actions use 40% opacity and accessible disabled semantics; data remains readable. |
| Loading | Retain caption/header and show a textual status plus progress indicator in the body; no empty blank table. |
| Error | Inline Error block above/within table; keep accessible headers and show recovery action. |

Use semantic table headers, row/column associations, units, and a caption. On small screens use labeled stacked rows or horizontal scrolling with a visible scroll cue and preserved semantics; do not silently remove columns.

### 6.7 Toasts / status messages

Use inline status blocks for persistent and form-related information. Toasts are reserved for brief, non-critical confirmations (for example, “Values cleared”). Never put an error, privacy notice, model limitation, or required decision only in a toast.

| State | Specification |
|---|---|
| Default | Surface with 1 px border; Success icon/text for successful confirmation; close button has 44 px target. |
| Hover | No color change; pause auto-dismiss if the toast is hoverable/focusable. |
| Focus | Close/action gets 3 px Primary ring; toast does not steal keyboard focus. |
| Disabled | Not applicable to passive message; any action follows button disabled behavior. |
| Loading | Use inline progress status, not a toast. |
| Error | Error is an inline alert with explicit message and recovery; it must not auto-dismiss. |

Announce toast through a polite live region. Auto-dismiss success-only toasts after at least 6 seconds; persistent messages remain until dismissed or resolved.

### 6.8 Status badges and alert panels

- Status pill uses 999 px radius, 8 px vertical / 10 px horizontal padding, Micro or Small text. Always include text, not just a colored dot.
- Success means action completed/values confirmed; Warning means caution, user review needed, or module in progress; Error means invalid/blocking failure.
- Alert panel uses a 4 px leading border in the semantic status color, a matching 10% opacity background, Text body, and a meaningful heading. Use role=status for non-urgent updates and role=alert only for important errors.
- Do not use Error styling for limitations, caveats, or research-gate status.

### 6.9 Progress and empty states

- Progress indicators always include text. Use Primary for progress; do not convey completion by motion alone.
- Respect reduced-motion settings; replace animation with a static status when requested.
- Empty states state why content is absent, whether that is expected, and the next valid action.

## 7. Accessibility and interaction rules

Target WCAG 2.2 AA for all screens and themes.

### Contrast and text

- Normal text contrast: at least 4.5:1. Large text (18 px regular or 14 px bold and above): at least 3:1. UI boundaries, icons that convey meaning, and focus indicators: at least 3:1 against adjacent colors.
- Verify every actual foreground/background combination in light and dark mode. The named palettes are token sets, not permission to use every pair.
- Do not encode meaning by color alone. Pair color with text, icon/shape, pattern, or position.
- Support browser/app zoom to 200% without losing content or function; at 400% zoom, layouts reflow to one column with no two-dimensional scrolling except data tables/charts that require it and have an equivalent summary.

### Keyboard and focus

- All controls and navigation work without a mouse. Use logical DOM/reading order, visible focus, and no keyboard traps except a modal while open.
- Standard tab order follows the screen's reading sequence. Enter/Space activate controls according to their native semantics. Escape closes safe dialogs and menus.
- Focus ring: 3 px Primary with 2 px offset; never remove the browser outline without this replacement. Ensure ring is visible on both Background and Surface.
- After form-submit error, focus the error summary or first invalid field and announce the error. On successful step change, move focus to the new page heading or status heading.
- Menus support arrow keys where appropriate, Escape to close, and return focus to the trigger.

### Screen readers and content

- Every input has a programmatic label, unit, required state, helper association, and error association. Placeholders are never labels.
- Use semantic headings in order, landmarks (header, nav, main, footer), buttons for actions and links for navigation.
- Announce asynchronous upload, parsing, model, and save states with a polite live region; announce blocking errors assertively only when necessary.
- Give charts a title, text summary, and data table or equivalent. Explain model output without relying on visual position or color.
- Use plain language, define technical terms, and avoid alarmist phrases. Keep non-diagnostic and model-limit notices visible in the relevant flow.

### Motion and touch

- Honor prefers-reduced-motion; no essential information may depend on animation.
- Keep transitions to 150–200 ms for state changes and avoid parallax, pulsing, or continuous decorative motion.
- Interactive targets are at least 44 × 44 px with adequate spacing. Do not place destructive and primary actions adjacent without separation.

## 8. Content style and prohibited patterns

- Use concise, direct, non-alarmist copy. Prefer “model estimate” or the exact model target over “your risk” when the evidence does not support an individual probability.
- Always distinguish measured Arogya Dristhi results from published-paper findings.
- Use “not evaluated” or “not available” when evidence is absent. Do not display fabricated placeholders, sample user scores, guessed report values, or unverified performance claims.
- Do not use diagnostic labels, treatment advice, urgency recommendations, causal claims, or “AI knows/understands your health” language.
- Do not add colors, fonts, gradients, decorative chart hues, domain-specific skins, or new component variants outside this file. If a future requirement appears to need a new token, update this design system first and then apply the documented token consistently.

## 9. Design QA checklist for every future screen

- Uses only approved color and typography tokens in both light and dark themes.
- Matches the screen layout and model-status behavior in Section 5 and the active module contract.
- Has default, hover, focus, disabled, loading, and error behavior for applicable controls.
- Keeps target, supported population, values used, explanation scope, limitations, and non-diagnostic notice clear where relevant.
- Has visible focus, keyboard support, semantic labels, contrast-compliant text, and no color-only meaning.
- Reflows at the specified breakpoints without hiding critical content.
- Provides text alternatives for charts and does not imply causality or a unified health score.
- Keeps lifestyle prediction unavailable until its PRD evidence gate passes.
