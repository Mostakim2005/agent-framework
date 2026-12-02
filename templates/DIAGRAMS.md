# Visual Architecture Diagrams (`DIAGRAMS.md`)
> **Human-Only Reference (Optional):** This file is strictly for human readers. Agents do **not** create, maintain, or update this file unless explicitly requested by the user.

## 1. System Map
```mermaid
flowchart TB
    UI([User Interface]) -->|action| Core[Core Logic / State]
    Core -->|read / write| Data[(Storage / Local DB)]
    Data -->|state| UI
```

## 2. Key Flows
*(Add flowcharts, sequence diagrams, or pivot comparisons here only when requested.)*
