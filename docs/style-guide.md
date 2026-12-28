# Aeqi Visual Design System & Frontend Style Guide

This style guide documents the exact visual design system implemented across the Aeqi frontend codebase. All values, tokens, and component specifications below are extracted directly from active production code.

---

## 1. Color System

The design system implements a dual-layer color architecture:
1. **Stone & Blueprint Palette**: Tailored in `@theme` for landing, authentication, and architectural layout framing.
2. **Semantic CSS Custom Properties**: Defined in `@layer base` (`:root` and `.dark`) for multi-theme workbench components and severity grading.

**Source File**: [`frontend/src/app/globals.css`](../frontend/src/app/globals.css)

### 1.1 Palette Definition Tokens (`@theme`)

| Token | Hex / Value | Role / Usage |
| :--- | :--- | :--- |
| `--color-stone-50` | `#fafaf9` | Lightest canvas, card inner fill, auth left panel background |
| `--color-stone-100` | `#f5f5f4` | Secondary panel fill, code row background |
| `--color-stone-200` | `#e7e5e4` | 1px architectural grid lines, section border dividers |
| `--color-stone-300` | `#d6d3d1` | Architectural corner registration dots, active input borders |
| `--color-stone-400` | `#a6a09b` | Sub-labels, secondary metadata, inactive tabs |
| `--color-stone-500` | `#79716b` | Body secondary text, tertiary tactile button borders |
| `--color-stone-600` | `#57534d` | Subtitle descriptions, secondary tactile bottom borders |
| `--color-stone-700` | `#44403b` | Form input labels, secondary bar charts |
| `--color-stone-800` | `#292524` | Primary tactile button hover state, metric card backgrounds |
| `--color-stone-850` | `#201d1b` | Announcement banner hover state |
| `--color-stone-900` | `#1c1917` | Primary tactile buttons, announcement banner, dark surface |
| `--color-stone-950` | `#0c0a09` | Heavy tactile bottom border (3D shadow depth), deep contrast text |
| `--color-blue-01` | `#ddebfc` | Blueprint tint, light active tab background |
| `--color-blue-02` | `#b0cff6` | Blueprint secondary accents, grid highlights |
| `--color-blue-03` | `#1252a1` | Blueprint schematic lines, accent links |
| `--color-blue-04` | `#0a3a74` | Deep blueprint background contrast |

| `--color-sage-01` to `-03` | `#dcebd3`, `#b3cfa5`, `#3b6830` | Olive green from the footer painting |
| `--color-apricot-01` to `-04` | `#fde3c8`, `#f2c597`, `#d97a2b`, `#8f4510` | Orange from the security drawing; `-03` marks weaker results in charts |

#### Section hues (public site)
Each section or page of the public site has one hue, set with a class on its outer element: `hue-sky`, `hue-sage` or `hue-apricot`. Components read four roles and never name a colour themselves.

| Role | Use |
| :--- | :--- |
| `--hue-wash` | Large quiet surfaces: section headers, button rows, side panels |
| `--hue-tint` | Small surfaces: heading highlight, icon tiles, the selected tab, the panel beside a page title |
| `--hue-line` | Corner dots and borders on tinted surfaces |
| `--hue-ink` | Icons and short labels |

Rules:
- One hue per section. The exception is a caution box, which is always `hue-apricot`.
- Text panels stay `stone-50`, so the tint frames the content instead of filling the page.
- Primary buttons stay `stone-900` and turn `blue-03` on hover. Selected cards are `blue-04`.
- Charts use `blue-03` for strong results and `apricot-03` for weaker ones and false alarms.
- Do not recolour the illustrations or the ground behind them. Do not add violet or gradients.
- Use `stone-600` or darker for text on a tint. `stone-500` does not reach 4.5:1 there.

---

### 1.2 Semantic Theme Tokens (Workbench & App Shell)

#### Surface & Text Tokens
| Token Name | Light Mode (`:root`) | Dark Mode (`.dark`) | Semantic Role |
| :--- | :--- | :--- | :--- |
| `--bg-app` | `#fafaf9` | `#0c0a09` | Base application canvas background |
| `--bg-card` | `#ffffff` | `#1c1917` | Default card, modal, and panel background |
| `--bg-card-muted` | `#f5f5f4` | `#292524` | Secondary/subtle card, header, and input fill |
| `--border-subtle` | `#e7e5e4` | `#34302c` | Default 1px borders and dividers |
| `--border-hover` | `#d6d3d1` | `#57534d` | Interactive hover borders |
| `--text-primary` | `#1c1917` | `#fafaf9` | Primary headings, table text, high-emphasis copy |
| `--text-secondary` | `#57534d` | `#d6d3d1` | Explanations, subtitles, secondary metadata |
| `--text-muted` | `#6f6862` | `#a6a09b` | Captions, dates, timestamps, table column headers |
| `--accent` | `#1252a1` | `#8fbaf3` | Primary action button, active tab indicator, focus ring |
| `--accent-hover` | `#0a3a74` | `#b0cff6` | Accent hover state |
| `--accent-subtle` | `#ddebfc` | `#172b4a` | Accent background tints, active finding highlight ring |
| `--accent-fg` | `#ffffff` | `#0c0a09` | Text and icons placed on an `--accent` fill (use instead of `text-white`) |

Every text/surface pair above is checked for WCAG AA (4.5:1) in both modes by `frontend/tests/theme-tokens.test.ts`, which also rejects slate, zinc and indigo values.

### 1.3 Workbench Primitives (`frontend/src/components/ui/`)

| Primitive | Use |
| :--- | :--- |
| `Frame` | Bordered card with `CornerDots`; optional `kicker` header strip and `actions`; `flush` for edge-to-edge tables |
| `Kicker` | Mono uppercase label above a heading or naming a panel |
| `TactileButton` / `tactileButtonClasses()` | Pressable mono-caps button (`primary`, `secondary`, `danger`; `sm`, `md`); the class helper styles links |
| `StatTile` / `StatGrid` | One measured number with a mono label, in a hairline grid |
| `EmptyState` | Dashed stone-grid placeholder with title, description and one action |

Import from `@/components/ui`. Severity and risk colors stay red/amber/emerald for meaning.

#### Severity Grading Tokens (Audit & Risk Engine)
Defined in [`frontend/src/app/globals.css`](../frontend/src/app/globals.css) and consumed by [`frontend/src/components/severity-pill.tsx`](../frontend/src/components/severity-pill.tsx):

| Severity Level | Property | Light Mode | Dark Mode | Visual Role |
| :--- | :--- | :--- | :--- | :--- |
| **Critical** | Icon / Base | `#dc2626` | `#ef4444` | ShieldAlert icon, border emphasis |
| | Background | `#fef2f2` | `#450a0a` | Pill container background |
| | Border | `#fecaca` | `#7f1d1d` | Pill container border |
| | Text | `#b91c1c` | `#fca5a5` | Pill label text |
| **High** | Icon / Base | `#ea580c` | `#f97316` | AlertTriangle icon |
| | Background | `#fff7ed` | `#431407` | Pill container background |
| | Border | `#fed7aa` | `#7c2d12` | Pill container border |
| | Text | `#c2410c` | `#fdba74` | Pill label text |
| **Medium** | Icon / Base | `#d97706` | `#f59e0b` | AlertCircle icon |
| | Background | `#fffbeb` | `#451a03` | Pill container background |
| | Border | `#fde68a` | `#78350f` | Pill container border |
| | Text | `#b45309` | `#fcd34d` | Pill label text |
| **Low** | Icon / Base | `#79716b` | `#a6a09b` | Info icon |
| | Background | `#fafaf9` | `#1c1917` | Pill container background |
| | Border | `#e7e5e4` | `#34302c` | Pill container border |
| | Text | `#44403b` | `#d6d3d1` | Pill label text |

#### Risk Assessment Band Colors
Consumed by [`frontend/src/components/risk-badge.tsx`](../frontend/src/components/risk-badge.tsx):
- **HIGH Band**:
  - Light: `bg-red-50 text-red-800 border-red-200` (Icon: `#dc2626` / `text-red-600`)
  - Dark: `dark:bg-red-950/40 dark:text-red-300 dark:border-red-800/60` (Icon: `#f87171` / `text-red-400`)
- **MEDIUM Band**:
  - Light: `bg-amber-50 text-amber-800 border-amber-200` (Icon: `#d97706` / `text-amber-600`)
  - Dark: `dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800/60` (Icon: `#fbbf24` / `text-amber-400`)
- **LOW Band**:
  - Light: `bg-emerald-50 text-emerald-800 border-emerald-200` (Icon: `#059669` / `text-emerald-600`)
  - Dark: `dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800/60` (Icon: `#34d399` / `text-emerald-400`)

---

## 2. Typography

Font definitions are configured in [`frontend/src/app/layout.tsx`](../frontend/src/app/layout.tsx) and `@theme` in [`frontend/src/app/globals.css`](../frontend/src/app/globals.css).

### 2.1 Font Families

| Font Family | Variable | Fallbacks | Primary Usage Area |
| :--- | :--- | :--- | :--- |
| **Inter (Sans)** | `--font-sans` / `--font-inter` | `var(--font-inter), system-ui, -apple-system, sans-serif` | Core UI, titles, body copy, descriptions, forms, tables |
| **DM Mono** | `--font-dm-mono` | `ui-monospace, SFMono-Regular, monospace` | Tactile buttons, kicker badges, partner headings, status labels |
| **JetBrains Mono** | `--font-mono` | `var(--font-mono), var(--font-dm-mono), ui-monospace, SFMono-Regular, monospace` | Terminal commands, telemetry data, clause codes, hashes, numbers |

> [!NOTE]
> `--font-sans` is defined as a theme token in `@theme` within [`frontend/src/app/globals.css`](../frontend/src/app/globals.css) referencing `var(--font-inter), system-ui, -apple-system, sans-serif`. Tailwind utility `font-sans` consumes this token across the application.

---

### 2.2 Typographic Hierarchy & Scale

| Semantic Role | Size | Weight | Line Height | Letter Spacing | CSS / Tailwind Classes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hero Title (`h1`)** | `36px` (sm: `46px`, lg: `54px`) | `400` (Normal) | `1.08` | `-0.03em` | `font-sans text-[36px] sm:text-[46px] lg:text-[54px] font-normal tracking-[-0.03em] leading-[1.08]` |
| **Section Title (`h2`)** | `30px` (sm: `36px`, lg: `42px`) | `400` (Normal) | `1.2` | `-0.02em` | `text-3xl sm:text-4xl lg:text-[42px] font-normal tracking-tight leading-tight` |
| **Workbench Title (`h1`)** | `24px` (sm: `30px`) | `600` (Semibold) | `1.25` | `-0.025em` | `text-2xl sm:text-3xl font-semibold tracking-tight text-[var(--text-primary)]` |
| **Auth Card Title (`h1`)** | `24px` (sm: `26px`) | `600` (Semibold) | `1.2` | `-0.02em` | `text-[24px] sm:text-[26px] font-semibold tracking-[-0.02em] leading-tight` |
| **Card / Dialog Title (`h2`/`h3`)**| `16px` (1rem) | `600` (Semibold) | `1.5` | `normal` | `text-base font-semibold text-[var(--text-primary)]` |
| **Body (Default)** | `14px` (0.875rem) | `400` (Normal) | `1.625` (`leading-relaxed`) | `normal` | `text-sm text-[var(--text-secondary)] leading-relaxed` |
| **Body (Large / Lead)** | `16px` (sm: `18px`) | `300` (Light) | `1.6` | `-0.01em` | `text-base md:text-lg font-light tracking-[-0.01em] text-stone-600 leading-relaxed` |
| **Caption / Fine Print** | `11px` to `12px` | `400` (Normal) | `1.4` | `normal` | `text-xs text-[var(--text-muted)]` or `text-[11px] text-stone-400` |
| **Architectural Kicker** | `10.5px` to `11px` | `600` (Semibold) | `1.2` | `1.4px` (`0.1em`) | `font-mono text-[10.5px] uppercase tracking-[1.4px] text-stone-600 font-semibold` |
| **Tactile Button Label** | `13px` | `500` (Medium) | `1.0` | `0.84px` | `font-mono text-[13px] uppercase tracking-[0.84px]` |
| **Code / Monospace Snippet** | `12px` to `13px` | `400` (Normal) | `1.5` | `normal` | `font-mono text-[13px] text-stone-900 tabular-nums` |

---

## 3. Spacing, Layout & Grid Systems

### 3.1 Architectural 1px Grid Layout (Landing Page)
The landing page uses a precision 3-column architectural grid with `gap-px` dividers that emulate blueprint drafting tables:

```tsx
// Grid container layout (e.g. Hero, Navbar, Sections)
className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
```

- **Left & Right Gutters**: `hidden md:block bg-stone-50` (or `bg-stone-900` in dark announcement bands)
- **Grid Dividers**: `bg-stone-200` (`#e7e5e4`) with `1px` gap
- **Architectural Spacer Strips**: `h-4 md:h-6 bg-stone-200` with 3-column cell structure
- **Corner Registration Marks**: `<CornerDots />` (`size-1.5 rounded-full bg-stone-300`) positioned at `top-3 left-3`, `top-3 right-3`, `bottom-3 left-3`, and `bottom-3 right-3`

**Source File**: [`frontend/src/components/landing/Icons.tsx`](../frontend/src/components/landing/Icons.tsx)

### 3.2 Workbench Application Container
- **App Workbench Container**: `max-w-5xl mx-auto px-4 py-8 sm:px-6 sm:py-12` ([`frontend/src/app/app/page.tsx`](../frontend/src/app/app/page.tsx))
- **Document Detail Split Workspace**: Full viewport height (`h-[calc(100vh-3.5rem)]`) grid splitting the PDF Viewer and Inspection Tabs (`grid-cols-1 lg:grid-cols-12`)
- **Header Shell**: `h-14 w-full max-w-7xl mx-auto px-4 sm:px-6` ([`frontend/src/components/header.tsx`](../frontend/src/components/header.tsx))
- **Auth Page Layout**: `h-screen max-h-screen w-full flex flex-col lg:flex-row overflow-hidden` ([`frontend/src/app/login/page.tsx`](../frontend/src/app/login/page.tsx))
  - Left Form Panel: `w-full lg:w-[48%] xl:w-[45%] h-full flex flex-col justify-between p-6 sm:p-8 lg:p-8 xl:p-10 overflow-hidden`
  - Right Graphic Panel: `w-full lg:w-[52%] xl:w-[55%] h-full overflow-hidden border-l border-stone-200`

### 3.3 Responsive Breakpoints
- `sm`: `640px`
- `md`: `768px` (Navbar desktop mode, 3-column architectural grid activates)
- `lg`: `1024px` (Two-column hero and split auth activation)
- `xl`: `1280px` (Expanded container max width: `1280px`)

---

## 4. Shape, Depth, Borders & Glassmorphism

### 4.1 Border Radius

The whole product uses square, drafted corners. Use `rounded-xs` (2px) for every card, frame, input, button, badge, chip, dialog and toast. The one exception is tactile buttons, which keep `rounded-md` to match the landing page CTAs. Use `rounded-full` only for status dots, corner registration dots and the progress bar. Do not use `rounded-lg`, `rounded-xl` or `rounded-2xl` in the workbench.

---

### 4.2 Elevation, Depth & Shadow Tokens

| Shadow | Usage |
| :--- | :--- |
| `shadow-xs` | Tactile buttons |
| `shadow-[0_1px_3px_rgba(0,0,0,0.03)]` | `Frame` cards |
| `shadow-[0_8px_24px_rgba(12,10,9,0.12)]` | Dropdown menus, toasts |
| `shadow-[0_16px_48px_rgba(12,10,9,0.18)]` | Dialogs |

Depth comes mostly from 1px borders and hairline grids, not shadows.

--- | :--- | :--- |
| `shadow-xs` | `0 1px 2px 0 rgba(0, 0, 0, 0.05)` | Tactile buttons, architectural card surfaces |
| `shadow-sm` | `0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1)` | App header icon, card panels |
| `shadow-md` | `0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)` | Selected finding card, floating elements |
| `shadow-lg` | `0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)` | Floating toasts (`ToastProvider`) |
| `shadow-xl` | `0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1)` | Modal dialogs (`DeleteDialog`) |

---

### 4.3 Tactile 3D Button Depth System
Buttons on landing and auth screens use physical top/side borders with a double-height bottom border to create physical extrusion:

```css
/* Dark Tactile Button */
background-color: #1c1917;
color: #fafaf9;
border-left: 1px solid #0c0a09;
border-right: 1px solid #0c0a09;
border-top: 1px solid #0c0a09;
border-bottom: 2px solid #0c0a09;
transition: all 0.15s ease;

/* Pressed/Active state: physical 1px depression */
:active {
  border-bottom-width: 1px;
  transform: translateY(1px);
}
```

---

### 4.4 Glassmorphism, Backdrops & Blueprint Backgrounds
- **Workbench Navigation Bar**: `backdrop-blur-md bg-[var(--bg-card)]/80 border-b border-[var(--border-subtle)]`
- **Dialog Modal Overlay**: `backdrop-blur-sm bg-black/40`
- **Auth Framing Box**: `backdrop-blur-xs bg-white/80 border border-stone-200/80`
- **Technical Blueprint Canvas Grid**:
  ```css
  background-color: #eaf2fd;
  background-image: 
    radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.85) 0%, rgba(219, 234, 254, 0.45) 60%, rgba(191, 219, 254, 0.75) 100%),
    linear-gradient(to right, rgba(255, 255, 255, 0.55) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.55) 1px, transparent 1px);
  background-size: 100% 100%, 80px 80px, 80px 80px;
  ```

---

## 5. Component Implementations & States

Build workbench screens from the primitives in `frontend/src/components/ui/` (section 1.3) and the shared components below. Each section names the source file; read it for exact classes rather than copying class strings from this guide.

### 5.1 Buttons
- **Tactile buttons** (`TactileButton`, `tactileButtonClasses()`): mono caps label, 2px bottom edge that compresses on press, visible focus ring. Variants `primary` (stone-900 fill, inverts in dark mode), `secondary` (stone-50 fill), `danger` (red-700). Sizes `sm` (32px) and `md` (40px). Use the class helper on links.
- **Destructive secondary action** (for example *Delete* in the report toolbar): `tactileButtonClasses("secondary", "sm")` plus red text.
- **Icon-only buttons**: `rounded-xs`, an `aria-label`, and the icon marked `aria-hidden`.
- Text on an `--accent` fill uses `text-[var(--accent-fg)]`, never `text-white` (dark mode's accent is light blue).

### 5.2 Inputs
`h-10 rounded-xs border-[var(--border-subtle)] bg-[var(--bg-card)]`, focus `border-[var(--accent)] ring-1 ring-[var(--accent)]`. Labels are mono caps (`font-mono text-[10.5px] uppercase tracking-[1.2px]`). Every input has a `<label>` or `aria-label`; placeholders are never the only name. Password fields set `autocomplete`.

### 5.3 Tags, pills and chips
- **Severity**: `SeverityPill` (`severity-pill.tsx`), mono caps on the `--sev-*` tokens.
- **Risk band**: `RiskBadge` (`risk-badge.tsx`), mono caps, red / amber / emerald.
- **Job status** (home table): Queued, Analysing, Retrying, Complete, Failed. Never show raw job states.
- **Filter chips** (findings, clauses): mono caps; active chips invert to `--text-primary` fill. Every toggle sets `aria-pressed`.
- **Page and clause references**: `p. 3`, `cl. 10`, `§ 4.2` in mono. Show a page only when it is known; never default to page 1.

### 5.4 Cards, frames and empty states
- `Frame` for sections: bordered card, corner dots, optional kicker header strip.
- Hairline grids (`gap-px` over `--border-subtle`) for stat tiles and definition lists (`StatGrid`, key terms, compare metrics).
- Selected list item: accent border plus `shadow-[inset_3px_0_0_var(--accent)]`.
- `EmptyState` for empty lists: dashed border, stone grid, one action.
- Clickable cards are real `<a>` or `<button>` elements, never `div` with `onClick`.

### 5.5 Notices
Square notices with a 1px border: amber for caveats and retries, red for errors (`role="alert"`), emerald for success (`role="status"`), blueprint accent (`--accent-subtle`) for neutral information. Show an error where the user is looking: inside an open dialog, not behind it.

### 5.6 Dialogs and toasts
- Dialogs (`DeleteDialog`, compare picker, settings): `rounded-xs`, stone overlay `bg-stone-950/40`, body then a `--bg-card-muted` footer with tactile buttons. Block dismissal while a destructive action runs. `DeleteDialog` takes optional `title` and `description`.
- Toasts (`toast-context.tsx`): one polite live region for the stack; individual toasts are not live regions.

### 5.7 PDF highlight overlays
Amber for findings (dashed when the location is approximate), blueprint `blue-03` when selected. Overlays are keyboard buttons named by finding title and page. Jumping to a page scrolls only the PDF pane.

### 5.8 Scrolling and focus rules
- Never call `scrollIntoView` inside the report: the page scrolls the window, so it also moves the page. Scroll the pane (`container.scrollTo`) instead.
- Don't wrap sticky toolbars in `overflow-hidden`; that breaks their offset.
- Keyboard shortcuts (findings Up/Down) are scoped to their list, never `window`.
- Don't use `focus:outline-none` without a visible replacement.

---

## 6. Motion, Transitions & Reduced-Motion

### 6.1 Keyframes & Timing

#### Highlight Selected Pulse
Defined in [`frontend/src/app/globals.css`](../frontend/src/app/globals.css):
```css
@keyframes highlight-pulse {
  0% {
    box-shadow: 0 0 0 0 rgba(79, 70, 229, 0.7);
    outline-color: rgba(79, 70, 229, 0.9);
  }
  50% {
    box-shadow: 0 0 0 8px rgba(79, 70, 229, 0);
    outline-color: rgba(79, 70, 229, 1);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(79, 70, 229, 0);
    outline-color: rgba(79, 70, 229, 0.9);
  }
}
.highlight-selected {
  animation: highlight-pulse 1.2s ease-out 1;
}
```

#### Schematic Fade In
```css
@keyframes schematicFadeIn {
  0% {
    opacity: 0;
    transform: translateY(3px) scale(0.995);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}
.animate-schematic-fade {
  animation: schematicFadeIn 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
```

#### Toast Notification Transition
- Class: `animate-in fade-in slide-in-from-bottom-2 duration-150` ([`frontend/src/components/toast-context.tsx`](../frontend/src/components/toast-context.tsx))

---

### 6.2 Accessibility & `prefers-reduced-motion`
Enforced globally in [`frontend/src/app/globals.css`](../frontend/src/app/globals.css):

```css
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
  .animate-schematic-fade {
    animation: none !important;
  }
}
```

---

## 7. Imagery, Schematic Drawings & Iconography

### 7.1 Isometric Engineering Schematics
- **Approach**: SVG-based 3D axonometric isometric drawings constructed with vector paths. No raster approximations.
- **Palette & Layering**:
  - Top isometric document sheet: fill `#ffffff` with stroke `#cbd5e1`
  - Shaded layers & bevels: fill `#f1f5f9` / `#e2e8f0`
  - Forensic highlight box: stroke `#2563eb` with fill `rgba(219, 234, 254, 0.45)`
  - Bounding box indicators: cyan-blue accents with high-precision corner registration
- **Drawings**:
  - Hero isometric: [`frontend/src/components/landing/HeroIsometricDrawing.tsx`](../frontend/src/components/landing/HeroIsometricDrawing.tsx)
  - Security scanning: [`frontend/src/components/landing/SecurityIsometricDrawings.tsx`](../frontend/src/components/landing/SecurityIsometricDrawings.tsx)

### 7.2 Icon Library & Sizing Standard
The application standardizes on **Lucide React** icons with custom architectural vector symbols in [`frontend/src/components/landing/Icons.tsx`](../frontend/src/components/landing/Icons.tsx):

| Icon Size | Utility Class | Dimension | Standard Component Usage |
| :--- | :--- | :--- | :--- |
| **Micro** | `size-2.5` | `10px` | External link badges, arrow chips |
| **Small** | `size-3` / `size-3.5` | `12px` - `14px` | Pill icons, copy buttons, Chevron toggles, table metadata |
| **Regular** | `size-4` / `size-4.5` | `16px` - `18px` | Form inputs (password eye), nav items, tab headers |
| **Medium** | `size-5` / `size-6` | `20px` - `24px` | Dropzone upload icon, modal dialog headers, empty states |
| **Large** | `size-8` / `size-10` | `32px` - `40px` | Processing spinners, empty state illustrations |

---

## 8. Voice, Tone & Copy Standards

### 8.1 Product Tone & Positioning Rules
- **Core Claim Rule**: Aeqi **"flags items for human review"**.
- **Prohibited Claims**: NEVER state that the system "detects fraud", "guarantees compliance", or "replaces legal counsel".
- **Evidence-First**: Every finding, risk score, and contradiction must cite concrete bounding-box coordinates or clause numbers.

### 8.2 Capitalization Guidelines

| UI Surface | Convention | Production Examples |
| :--- | :--- | :--- |
| **Page Headings & Titles** | Sentence Case | `"Review contracts for tampering, contradictions and key terms"`, `"Sign in to Aeqi"` |
| **Architectural Badges / Kickers** | ALL CAPS (Monospace) | `"PDF FORENSICS"`, `"NEW"`, `"EVALUATION RECALL"`, `"TRUSTED BY TEAMS AT"` |
| **Tactile Buttons (Landing / Auth)**| ALL CAPS (Monospace) | `"TRY FOR FREE"`, `"BOOK DEMO"`, `"SIGN IN"`, `"CREATE ACCOUNT"` |
| **Standard UI Buttons (Workbench)**| Sentence / Title Case | `"Resend verification link"`, `"Upload PDF Contract"`, `"Delete"`, `"Cancel"` |
| **Table Headers** | ALL CAPS (Tracking-Wider) | `"DOCUMENT"`, `"UPLOADED"`, `"STATUS"`, `"RISK ASSESSMENT"`, `"ACTIONS"` |

---

## 9. Design System "Do and Don't" Checklist

### Do:
- **DO** use the architectural 1px grid layout (`gap-px bg-stone-200`) when constructing landing or marketing sections.
- **DO** use `--bg-app`, `--bg-card`, `--border-subtle`, and `--text-primary` CSS variables for all new internal workbench pages to ensure seamless light/dark mode support.
- **DO** wrap all severity badges in the dedicated [`SeverityPill`](../frontend/src/components/severity-pill.tsx) component rather than manually writing colored spans.
- **DO** include corner dots (`CornerDots`) on elevated landing cards and tactile action strips.
- **DO** maintain strict keyboard accessibility (`focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]`).
- **DO** include `tabular-nums` on any numbers, timestamps, percentages, and risk scores.

### Don't:
- **DON'T** use the deprecated name `ClauseGuard` in any user-facing text, page title, or aria label—always use `Aeqi`.
- **DON'T** create standalone scroll containers on login/signup auth screens; auth cards must sit framed and centered in a fixed `overflow-hidden` viewport.
- **DON'T** use floating arbitrary RGB/HEX colors outside of the `@theme` stone palette and semantic CSS variables.
- **DON'T** use rounded corners beyond `rounded-xs` in the workbench (Section 4.1).
- **DON'T** remove `active:translate-y-[1px]` from tactile buttons; this physical feedback is an essential brand characteristic.
