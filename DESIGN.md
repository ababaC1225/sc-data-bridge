---
name: SC Data Bridge
description: A legible scientific workspace for inspecting, mapping, converting, and verifying single-cell data.
colors:
  paper: "#f6f5f0"
  ink: "#252620"
  muted: "#68685c"
  line: "#d4d4c8"
  vermilion: "#b34532"
  vermilion-hover: "#953724"
  wash: "#eee6db"
  field: "#fffefa"
  olive: "#555e47"
  olive-hover: "#434d37"
  sidebar: "#e9e9df"
  white: "#ffffff"
typography:
  display:
    fontFamily: '"Bridge Display", "Songti SC", "SimSun", serif'
    fontSize: "88px"
    fontWeight: 600
    lineHeight: 1.22
    letterSpacing: "-0.035em"
  display-phone:
    fontFamily: '"Bridge Display", "Songti SC", "SimSun", serif'
    fontSize: "68px"
    fontWeight: 600
    lineHeight: 1.22
    letterSpacing: "-0.035em"
  title:
    fontSize: "32px"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "-0.02em"
  body:
    fontFamily: '"Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
    fontSize: "24px"
    lineHeight: 1.6
  caption:
    fontSize: "22px"
    lineHeight: 1.65
  navigation:
    fontSize: "26px"
  button:
    fontSize: "24px"
    fontWeight: 500
    lineHeight: 1.4
  metric:
    fontSize: "60px"
    fontWeight: 500
rounded:
  control: "4px"
spacing:
  small: "8px"
  control: "12px"
  compact: "16px"
  medium: "24px"
  section: "32px"
  large: "48px"
components:
  button-primary:
    backgroundColor: "{colors.vermilion}"
    textColor: "{colors.white}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "12px 20px"
  button-primary-hover:
    backgroundColor: "{colors.vermilion-hover}"
    textColor: "{colors.white}"
  button-secondary:
    backgroundColor: "{colors.field}"
    textColor: "#32372b"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "12px 20px"
  input:
    backgroundColor: "{colors.field}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  navigation-active:
    backgroundColor: "{colors.olive}"
    textColor: "{colors.white}"
    typography: "{typography.navigation}"
    rounded: "{rounded.control}"
    padding: "16px 12px"
  guide:
    backgroundColor: "{colors.wash}"
    rounded: "{rounded.control}"
    padding: "30px 32px"
  file-badge:
    backgroundColor: "#e9eedf"
    textColor: "#4e6341"
    rounded: "{rounded.control}"
    padding: "16px"
---

# Design System: SC Data Bridge

## Overview

The implemented workspace uses a scientific print vocabulary: a warm paper surface, an expressive Chinese serif headline, restrained vermilion emphasis, and olive navigation. This document records the current code-led design; its descriptive names are documentation, not a claim of a separately approved palette or metaphor.

Large, readable type and native Streamlit task controls support inspection, explicit mapping, conversion, and verification. The header illustration is an abstract structural diagram, not a plot of a user's data.

**Key Characteristics:**
- Large text that preserves the user's requested doubling of the previous small typography.
- Flat paper surfaces, fine dividing rules, and gently rounded controls.
- A distinctive display headline alongside practical sans-serif form text.

## Colors

The primary vermilion marks the headline emphasis, primary actions, current workflow stage, and visible focus. Its deeper hover variant preserves the action hierarchy. Olive identifies selected navigation and supports completion indicators.

Paper is the main canvas; ink and muted text establish reading hierarchy. An olive figure with light labels anchors the header; a pale, fully bordered import surface separates the primary task. The warmer wash groups guidance, the pale sidebar separates navigation, and field surfaces distinguish editable controls. Fine neutral rules divide sections without enclosing every region in a card. Color values in the frontmatter are normative.

## Typography

The display face is bundled at `src/sc_data_bridge/assets/bridge-display.ttf` and injected as the `Bridge Display` family by `ui.py`; it needs no external font request. The sans-serif stack supports Chinese and Latin text. File suffixes use monospace; step indices and metrics use tabular numerals.

**The Readable Scale Rule.** Preserve at least twice the old sizes: body and buttons (12 → 24px), captions (11 → 22px), navigation (13 → 26px), section titles (16 → 32px), and the headline (44 → 88px desktop; 34 → 68px phone). The smaller supporting labels in the current system range from 18–22px; they are not substitutes for body text.

Streamlit's theme base font size is 32px, supporting enlarged framework text and the table's 28px type. Dataframes use 60px rows. Explicit CSS controls the body, captions, forms, navigation, and headline sizes; do not reduce the framework root to shrink chrome.

## Layout

The main container has a maximum width of 1800px and desktop padding of 64px 56px 40px. The expanded sidebar is 300px wide. Framework header height and minimum height are both 56px; sidebar header minimum height is also 56px.

At viewport widths of 1550px or less, main horizontal padding becomes 36px. At a main-content container width of 1100px or less, import and guidance columns stack. At 780px or less, the hero becomes one column; its illustration remains visible. This is a container breakpoint, so an open sidebar affects it.

At viewport widths of 700px or less, main horizontal padding becomes 22px, the headline uses its phone size, and the four-stage workflow becomes two columns. Sidebar width is capped by the viewport minus 36px. File badges wrap; form and body text retain their full sizes.

## Elevation & Depth

Custom workspace surfaces use no decorative shadows. The abstract matrix-to-matrix mapping figure uses a single 700ms clipped reveal; reduced-motion preferences disable it. Background tones, thin borders, whitespace, and top rules establish grouping. Native Streamlit overlays retain framework behavior. Buttons transition background and border color over 160ms with ease-out timing; reduced-motion preferences disable transitions and smooth scrolling.

## Shapes

Buttons, fields, expanders, alerts, navigation selections, guidance, upload zones, and file badges share small rounded corners. Fine rules create the page structure. Small round dots signal local processing or an inspected file; the line icons and matrix/scatter illustration remain simple and geometric.

## Components

- **Buttons:** native Streamlit controls, at least 60px tall, with the primary vermilion treatment and pale secondary treatment. Secondary hover uses a pale olive surface and darker border. Disabled primary actions use a muted warm surface.
- **Fields:** native input, textarea, selection, radio, and checkbox behavior. Text fields are at least 56px tall; selects at least 58px. Pale surfaces and fine olive-gray borders distinguish fields.
- **Focus:** links, buttons, inputs, and expander summaries receive a visible 3px vermilion outline with a 4px offset.
- **Navigation:** numbered sidebar links use a solid olive selection, white text, and a darker selected hover. Unavailable destinations remain visibly subdued.
- **Workflow:** a ruled four-step strip distinguishes the current stage in vermilion and completed stages in olive, with numbered circular markers, a filled current marker, and a check mark as well as color.
- **Guidance:** a warm flat panel groups the format route and preservation information. Desktop padding reduces at the two viewport breakpoints.
- **File badge:** a pale green row combines a status dot, wrapping filename, and readable size. It is informational, not an action.
- **Tables and metrics:** readable dataframe rows support inspection; metrics use large tabular values and a top rule rather than raised cards.

## Do's and Don'ts

- **Do** preserve the documented doubled text sizes across desktop and phone layouts.
- **Do** keep native task controls, visible keyboard focus, and reduced-motion support.
- **Do** use dividers and restrained surface tones to group scientific information.
- **Don't** shrink the framework font root to repair toolbar spacing; adjust the chrome dimensions.
- **Don't** present the abstract header illustration as measured research data.
- **Don't** introduce font-service dependencies for the bundled display face.


## Interactive motion and color (December 2026)

The mapping illustration is the focal animation: eight light dashes travel along the mapping
curves on a 2.8-second cycle, while matrix cells illuminate on staggered 3.6-second cycles.
It is an abstract demonstration, never an indication of conversion progress. A visible
pause/play button controls the loop. IntersectionObserver and document visibility pause it
when offscreen or in a hidden tab. Reduced motion produces a static matrix and hides particles.
Older Streamlit builds without JavaScript-enabled st.html retain the static illustration.

The figure uses olive-hover #434d37 and transitions to warm clay #753d30 on hover; its light
labels remain legible. Matrix highlights use #d78b66 as decoration only. The title responds
with olive emphasis. Active and complete steps use warm and green fills respectively.
Import focus uses a full vermilion border and a soft offset shadow. Primary-button hover
switches to dark olive, while guide and metric hover switch from green wash to warm wash.
Controls remain stationary; only decorative child icons move. Feedback transitions last
180–280ms; the larger illustration color change lasts 450ms. No new animation dependency.
