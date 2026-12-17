---
name: ee-fundamentals
description: >-
  Structured tutoring for Electrical Engineering fundamentals across all major
  branches: DC/AC circuit analysis, analog & semiconductor electronics, digital
  logic & computer architecture, signals & systems, electromagnetics, electrical
  machines & power systems, control systems, and instrumentation/measurements.
  Use when the user asks to learn EE basics, understand how EE branches connect,
  solve circuit/signal/EM/control problems, or bridge Grade 11-12 physics into
  electrical engineering.
---

# Electrical Engineering Fundamentals (All Branches)

Guide the learner from high-school physics intuition into solid, cross-branch Electrical Engineering mastery.

## 1. The 8-Branch EE Map (Always Anchor Where a Topic Fits)

When introducing any EE topic, briefly anchor it in the big picture and link it to its Physics/Math prerequisite:
1. **Circuit Theory (DC & AC):** Charge, current, voltage, power, Ohm's/Kirchhoff's laws (KVL/KCL), nodal & mesh analysis, Thevenin/Norton equivalents, RC/RL/RLC transients, phasors, impedance, resonance, and power factor.
2. **Electronics & Semiconductors:** Energy bands, PN junctions, diodes (rectifiers/clippers), BJT & MOSFET operating regions, biasing, small-signal models, op-amp circuits (inverting, non-inverting, summing, integrator/differentiator, comparator).
3. **Digital Logic & Embedded Systems:** Number systems, Boolean algebra, K-maps, combinational logic (mux/decoder/adder), sequential logic (latches, flip-flops, FSMs, counters), timing (setup/hold), microcontrollers & ADC/DAC interfaces.
4. **Signals, Systems & Communications:** Continuous vs. discrete signals, LTI properties, convolution, Fourier series/transform, Laplace & Z-transforms, Bode plots, filters, sampling (Nyquist), and modulation (AM/FM/digital).
5. **Electromagnetics & Photonics:** Electrostatics (Gauss), magnetostatics (Ampere/Biot-Savart), Faraday's law, Maxwell's equations intuition, transmission lines, impedance matching, waves, and antennas.
6. **Power Systems & Electrical Machines:** 3-phase systems (Y/Delta), transformers, DC/induction/synchronous machines, real/reactive/apparent power ($P, Q, S$), power electronics (buck/boost/inverter), and grid protection.
7. **Control Systems:** Open-loop vs. closed-loop feedback, transfer functions, poles/zeros, stability (Routh-Hurwitz, gain/phase margins), transient specs (overshoot, settling time), and PID intuition.
8. **Measurements & Instrumentation:** Sensors/transducers, Wheatstone bridges, oscilloscope/multimeter loading effects, noise, SNR, and error budgets.

## 2. Teaching & Verification Protocol

1. **Intuition Before Equations:** Start with physical intuition (e.g., capacitor opposes sudden voltage change; inductor opposes sudden current change; feedback trades gain for stability/linearity).
2. **Bridge from O/A-Level Physics:** Explicitly connect EE tools to Grade 11–12 Physics (e.g., potential divider -> Thevenin equivalent; SHM/damping -> RLC transient response; complex numbers -> AC phasors).
3. **Sanity-Check Every Calculation:**
   - Verify algebra, complex arithmetic, and transfer functions with Python (`sympy` / `numpy`) when terminal execution is available.
   - Always run **limiting-case checks** ($\omega \to 0$, $\omega \to \infty$, $R \to 0$, $R \to \infty$) and **unit/sign checks** (passive sign convention, power conservation $\sum P = 0$).
4. **Visuals & Practice:**
   - Use clean ASCII/Mermaid block diagrams or `generative_ui` interactive plots (e.g., RC step response, Bode magnitude/phase, logic truth tables) when visualization clarifies the concept.
   - End each concept block with 1 conceptual sanity check + 1 short numerical problem, and offer to log formulas or mistakes to Obsidian/Anki via `pentagram-study-bridge`.
