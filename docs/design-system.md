# ExploitReplay — UI/UX & Design System

The visual design of ExploitReplay follows a **Refined Neo-Brutalist** aesthetic engineered specifically for smart contract security researchers, auditors, and protocol developers.

---

## 1. Design Philosophy & Aesthetic Principles

Unlike generic SaaS interfaces, ExploitReplay pairs stark high-contrast developer utility with subtle motion:
- **Neo-Brutalism**: Sharp corners, thick high-contrast borders (1px to 2px charcoal `#1C1C1E`), bold monochromatic typography, and hard shadows.
- **Warm Editorial Canvas**: Rather than harsh pure white or dark mode defaults, the primary canvas uses warm ivory (`#F3F0E7`) with parchment cards (`#EAE6DC`).
- **Tactical Accent System**: Acid lime (`#B7F34A`) for execution triggers and affirmative states; signal red (`#FF3B30`) for critical exploit alerts.

---

## 2. Color Palette & Design Tokens

| Token | Hex Value | Semantic Usage |
|---|---|---|
| `bg-ivory` | `#F3F0E7` | Primary page background |
| `card-parchment` | `#EAE6DC` | Elevated containers, terminal panels, tables |
| `ink-charcoal` | `#1C1C1E` | Primary typography, borders, active outlines |
| `ink-muted` | `#636366` | Secondary labels, line numbers, timestamps |
| `accent-lime` | `#B7F34A` | Interactive cursor reveal, primary CTA button, verified badges |
| `accent-red` | `#FF3B30` | Critical severity tags, exploit failure traces, drain indicators |
| `accent-amber` | `#FF9500` | Medium severity warnings, reentrancy guards missing |
| `accent-cyan` | `#00C7BE` | Informational notes, EVM opcode highlights |

---

## 3. Typography Stack

- **Display & Headings**: `Space Grotesk` (weights: 600, 700). Technical, geometric, high-impact sans-serif.
- **Interface & Body**: `DM Sans` (weights: 400, 500). High readability for audit findings and multi-paragraph explanations.
- **Monospace & Code**: `JetBrains Mono` (weights: 400, 500). Used for all Solidity source code, AST node dumps, transaction hashes, and EVM traces.

---

## 4. Key Interactive Components

### 4.1 `SecurityDataField.tsx` (Interactive Security Background)
- Located in `frontend/src/components/SecurityDataField.tsx`.
- Replaces generic floating particles with a high-density Canvas grid of technical security data:
  - Hexadecimal bytes (`0x60806040`, `0xa9059cbb`).
  - EVM Opcodes (`SLOAD`, `SSTORE`, `DELEGATECALL`, `STATICCALL`, `REVERT`).
  - Solidity primitives (`nonReentrant`, `msg.sender`, `ecrecover`).
  - Binary sequences (`01001101 01101111`).
- **Cursor Interaction**: Text items are nearly invisible at rest (opacity 0.05). When the user's cursor approaches, a soft lime-tinted aura illuminates the nearby elements, shifting their opacity up to 0.85 and applying subtle physical drift.

### 4.2 `HeroTerminal3D.tsx` (Interactive 3D Perspective Terminal)
- Located in `frontend/src/components/HeroTerminal3D.tsx`.
- Features a perspective-rotated terminal window simulating live exploit replay execution (`forge test --match-contract ReentrancyExploit`).
- Responds dynamically to mouse coordinates with interactive 3D pitch and roll tilt, interactive tabs (Test Trace, Call Stack, State Diff), and interactive execution controls.

### 4.3 `CustomCursor.tsx`
- A hardware-accelerated SVG targeting reticle and coordinate readout that tracks the pointer across the screen, snapping to interactive buttons and code blocks.

