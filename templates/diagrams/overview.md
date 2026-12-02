# Visual Architecture Diagrams (`docs/diagrams/`)
> **Human-Only Reference (Optional):** Files inside `docs/diagrams/` are strictly for human readers. Agents do **not** create, maintain, or update them unless explicitly requested by the user. *(Default to Mermaid `.md`; use `.canvas`/`.svg`/`.png` only when justified. Never place `.html` files in `docs/` — save disposable HTML previews to `%USERPROFILE%\Downloads\`.)*

## 1. System Map
```mermaid
flowchart TB
    UI([User Interface]) -->|action| Core[Core Logic / State]
    Core -->|read / write| Data[(Storage / Local DB)]
    Data -->|state| UI
```

## 2. Key Flows
*(Add flowcharts, sequence diagrams, or pivot comparisons here — or as separate files in `docs/diagrams/` — only when requested.)*
