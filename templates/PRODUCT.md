# Product Intent & Feature Map (`PRODUCT.md`)
Permanent source of truth for what the app must do and feel like (invariant intent, decoupled from implementation details).

## 1. Core Vision & User Experience Intent
* **What This App Does:** [1–2 plain-English sentences]
* **How It Must Feel to Use:** [Key UX expectations, Light/Dark theme parity, speed, offline capability]
* **Non-Goals (Explicitly Excluded):** [Features or scope intentionally left out to prevent scope creep]

## 2. Active Features (Do Not Break)

### Feature Name
* **User Intention:** [Why the user wanted this and how it must behave.]
* **Visual / UI Behavior:** [Where it lives on screen and how the user interacts with it.]
* **Verified By:** `tests/feature.test.ts :: testFeatureBehavior` *(or CLI smoke command, e.g., `app-cli status --json`)*

## 3. Planned Features & Wishlist

### Planned Feature Name
* **User Intention:** [What we plan to build, merge from another app, or revisit later.]
