---
name: Apex Light Terminal
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#45464d'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#76777d'
  outline-variant: '#c6c6cd'
  surface-tint: '#565e74'
  primary: '#000000'
  on-primary: '#ffffff'
  primary-container: '#131b2e'
  on-primary-container: '#7c839b'
  inverse-primary: '#bec6e0'
  secondary: '#904d00'
  on-secondary: '#ffffff'
  secondary-container: '#fe932c'
  on-secondary-container: '#663500'
  tertiary: '#000000'
  on-tertiary: '#ffffff'
  tertiary-container: '#002114'
  on-tertiary-container: '#069669'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dae2fd'
  primary-fixed-dim: '#bec6e0'
  on-primary-fixed: '#131b2e'
  on-primary-fixed-variant: '#3f465c'
  secondary-fixed: '#ffdcc3'
  secondary-fixed-dim: '#ffb77d'
  on-secondary-fixed: '#2f1500'
  on-secondary-fixed-variant: '#6e3900'
  tertiary-fixed: '#85f8c4'
  tertiary-fixed-dim: '#68dba9'
  on-tertiary-fixed: '#002114'
  on-tertiary-fixed-variant: '#005137'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  display-lg:
    fontFamily: IBM Plex Sans
    fontSize: 2.25rem
    fontWeight: '600'
    lineHeight: 2.75rem
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: IBM Plex Sans
    fontSize: 1.75rem
    fontWeight: '600'
    lineHeight: 2.25rem
    letterSpacing: -0.015em
  headline-lg-mobile:
    fontFamily: IBM Plex Sans
    fontSize: 1.375rem
    fontWeight: '600'
    lineHeight: 1.75rem
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: IBM Plex Sans
    fontSize: 1.125rem
    fontWeight: '600'
    lineHeight: 1.5rem
    letterSpacing: -0.01em
  body-lg:
    fontFamily: IBM Plex Sans
    fontSize: 1rem
    fontWeight: '400'
    lineHeight: 1.5rem
    letterSpacing: 0em
  body-md:
    fontFamily: IBM Plex Sans
    fontSize: 0.875rem
    fontWeight: '400'
    lineHeight: 1.25rem
    letterSpacing: 0em
  body-sm:
    fontFamily: IBM Plex Sans
    fontSize: 0.75rem
    fontWeight: '400'
    lineHeight: 1rem
    letterSpacing: 0.01em
  data-mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 1.125rem
    fontWeight: '500'
    lineHeight: 1.5rem
    letterSpacing: -0.02em
  data-mono-md:
    fontFamily: JetBrains Mono
    fontSize: 0.875rem
    fontWeight: '500'
    lineHeight: 1.25rem
    letterSpacing: 0em
  data-mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 0.75rem
    fontWeight: '500'
    lineHeight: 1rem
    letterSpacing: 0.02em
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 0.6875rem
    fontWeight: '600'
    lineHeight: 0.875rem
    letterSpacing: 0.08em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 0.75rem
  gutter-lg: 1rem
  margin: 1rem
  margin-lg: 1.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

This design system delivers a high-density, institutional-grade financial trading environment that reinterprets traditional dark terminals through a dual-tone hybrid architecture. By pairing a stark, crisp light canvas with deep obsidian and slate analytical modules, it bridges high-velocity analytical workspaces with executive-level daylight readability.

### Target Persona & Tone
- **Audience:** Quantitative traders, portfolio analysts, risk managers, and institutional fintech operators managing complex capital flows.
- **Tone:** Authoritative, razor-sharp, disciplined, and frictionless.
- **Aesthetic Movement:** High-Contrast Hybrid Brutalism mixed with Technical Modernism. Clean negative space frames rigorous, data-dense obsidian modules without visual fatigue.

### Core Visual Principles
- **Dual-Field Structure:** The ambient canvas remains clean and radiant, while operational components, transaction logs, and execution desks inhabit deep slate and obsidian volumes.
- **Precision First:** Crisp borders, hairline dividers, tabular numeral alignments, and zero superfluous ornamentation.
- **Calculated Color Signatures:** Financial states take immediate visual precedence—rich amber-gold for liquidity thresholds and execution alerts, razor emerald for yield and bids, and uncompromising crimson for drawdowns and asks.

## Colors

The palette establishes an uncompromising hybrid structure. The background canvas uses sterile whites and slate-greys (`#FFFFFF`, `#F8FAFC`), while primary structural modules and execution surfaces drop into deep obsidian slate (`#0F172A`, `#1E293B`).

### Functional Color Matrix
- **Module Anchors (Primary):**
  - Dark Canvas Modules: `#0F172A`
  - Elevated Terminal Surfaces: `#1E293B`
  - Subtle Inset Toolbars: `#334155`
- **Institutional Accents (Secondary):**
  - Apex Amber: `#D97706` (Base execution, orders, active telemetry)
  - Amber Glow: `#F59E0B` (Hover states, pending limits)
- **Market State Indicators:**
  - Bullish / Yield (Tertiary): `#059669` (Dark mode/module text: `#10B981`)
  - Bearish / Drawdown: `#E11D48` (Vibrant crimson warning)
- **Grid & Outlines:**
  - Light Field Dividers: `#E2E8F0`
  - Slate Container Dividers: `#334155`
  - Focus Ring: `#D97706` with 2px sharp offset

## Typography

The type scale integrates the structural legibility of `IBM Plex Sans` for navigation, headlines, and general interface mechanics with `JetBrains Mono` for all price ticks, order book ladders, financial metrics, and status badges.

### Typographic Rules
- **Monospace Enforcement:** All quantitative financial data, order quantities, execution timestamps, and balance figures must use `JetBrains Mono` with tabular numeral sizing enabled (`font-variant-numeric: tabular-nums`).
- **Data Densification:** `label-caps` must render in uppercase to ensure instant hierarchy in tightly-packed metric cards and module header bars.
- **Line Heights:** Tightly clamped to prevent unwanted vertical drift across dense, multi-pane layouts.

## Layout & Spacing

This design system uses a modular grid designed for variable density dashboards, trading ladders, and multi-chart workspaces.

### Grid Architecture
- **Desktop (1440px+):** 12 or 24 micro-column grid. Column gutters default to `0.75rem` (`12px`) for high data pack-rates, expanding to `1rem` on wide executive views. Modules fill 100% height of parent viewports using flexible dockpanes.
- **Tablet (768px - 1439px):** 8-column layout. Workspace modules collapse secondary depth windows into tabbed segments while retaining primary order entry and ticker streams.
- **Mobile (<768px):** Single-column stacked stream. Margins set to `1rem`. Secondary order parameters compress into bottom sheets.

### Spacing Principles
- Compact layout padding (`space-xs` to `space-sm`) dominates data grids and trade ladders to maximize visible terminal rows without scrolling.
- Module padding ranges strictly between `space-sm` (`8px`) for utility panels and `space-lg` (`16px`) for primary transaction zones.

## Elevation & Depth

Visual hierarchy is maintained via stark tonal contrast and precision outlines rather than soft, ambient blurring.

### Layer Hierarchy
1. **Canvas Layer (Base):** Crisp light wash (`#F8FAFC` to `#FFFFFF`) with `#E2E8F0` structural frame divisions.
2. **Terminal Modules (Inset & Primary):** `#0F172A` deep obsidian panels sitting directly on the light canvas. Outlined with hairline 1px `#334155` borders to define absolute borders without drop shadows.
3. **Elevated Trays & Toolbars:** `#1E293B` surfaces nested inside `#0F172A` modules. Provides visual containment for execution strips and sub-tab bars.
4. **Modal Overlays & Popovers:** `#0F172A` surfaces floating over canvas with a razor 1px border (`#D97706` when active or focused) and a tight, dense drop shadow: `0 8px 16px -2px rgba(15, 23, 42, 0.4), 0 0 0 1px #334155`.

### Borders Over Shadows
Shadows are minimized in favor of crisp 1px borders. This prevents fuzzy visual bleeding in dense workspaces and reinforces an institutional, tool-first tactile surface.

## Shapes

The design system enforces a disciplined, near-sharp geometry (`roundedness: 1` = `0.25rem` / `4px`). 

### Implementation Guidelines
- **Core Elements (Buttons, Inputs, Badges):** Fixed 4px corner radii (`0.25rem`). This provides industrial sharpness while avoiding the harshness of raw 0px corners.
- **Large Panels & Terminal Cards:** 8px maximum radius (`rounded-lg` / `0.5rem`). Keeps heavy obsidian cards crisp against the light background.
- **Pill Exception:** Pure rounded pills are strictly forbidden except for live market state indicators (e.g., circular ping/pulse status lights).

## Components

### Buttons
- **Primary Execution (Amber):** Solid `#D97706` background, `#FFFFFF` text, 4px radius. Font: `IBM Plex Sans` 13px Semi-bold. Hover: `#F59E0B`. Active: `#B45309`.
- **Bid (Buy) Button:** Deep emerald green `#059669` fill with pure white label. Hover: `#10B981`.
- **Ask (Sell) Button:** Vibrant crimson `#E11D48` fill with pure white label. Hover: `#F43F5E`.
- **Secondary Slate Module Button:** Transparent background inside obsidian modules, 1px `#334155` border, `#94A3B8` text, hover: `#1E293B` background and `#F8FAFC` text.

### Chips & Badges
- **Status Badges:** `JetBrains Mono` 11px uppercase (`label-caps`). Flat dark background (`#1E293B`), 1px border colored according to market state (`#059669` bullish, `#E11D48` bearish, `#D97706` warning), paired with a 6px solid circular indicator.
- **Filter Chips:** 4px radius, light grey `#F1F5F9` on canvas or `#1E293B` inside modules, text `#475569` or `#CBD5E1`.

### Input Fields
- **Data Entry Fields:** Inset `#020617` or `#0F172A` container inside dark modules; `#FFFFFF` canvas field when placed on light desk areas. 
- **Borders:** 1px `#334155` (dark) or `#CBD5E1` (light). On focus: 1px `#D97706` with no blur shadow.
- **Typography:** Numeric entries must use `JetBrains Mono` with right-aligned currency and ticker unit suffixes.

### Checkboxes & Radio Buttons
- **Checkboxes:** 14px square, 2px border radius. Unchecked: `#334155` border. Checked: `#D97706` background with high-contrast `#FFFFFF` check icon.
- **Radios:** 14px circular, active with a solid 6px `#D97706` core dot.

### Module Cards & Terminal Containers
- **Container Structure:** Inset deep slate `#0F172A` box surrounded by an external `#FFFFFF` or `#F8FAFC` margin. 
- **Module Headers:** Fixed 36px height, `#1E293B` background, bordered bottom by 1px `#334155`. Title set in `label-caps` (`#94A3B8`). Header actions (maximize, collapse, pin) rendered in low-opacity SVG icons.

### Data Tables & Depth Ladders
- **Row Heights:** Tight 24px–28px density.
- **Row Hover:** `#1E293B` background sweep on dark modules; `#F1F5F9` on light areas.
- **Alignment:** Alphanumeric left-aligned (`IBM Plex Sans`), timestamps center-aligned (`JetBrains Mono`), monetary balances and volumes strictly right-aligned (`JetBrains Mono`).