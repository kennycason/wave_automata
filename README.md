## Quantum-Cellular Automation Engine 🌊⚛️

A sandbox that bridges the gap between neural networks and classical particle simulations
It uses continuous wave-based fields to drive physics, then projects them into a discrete, zoomable cellular automaton view for observation.

Think of it as a toy universe: matter clumps under gravity, compresses into fusion, explodes outward, and evolves into new "species" — all emerging from simple local rules.


## Key Concepts
- Wave Fields Underneath: physics is computed on continuous grids, not particles
- FFT Gravity: long-range attraction solved in O(n log n) instead of O(n²)
- Discrete Observer Layer: density → “atoms,” blobs, and species for a cellular-automaton feel
- Emergent Fusion/Explosion Cycle: compression triggers fusion → energy → blast → decay → repeat

## Getting Sarted

```bash
# install deps
pip install -r requirements.txt

# run the interactive simulation
python quantum_visualizer.py
```

## Screenshots & Videos

<img src="screenshot.png" width="45%" alt="Quantum Automata Screenshot 1">
<img src="screenshot6.png" width="45%" alt="Quantum Automata Screenshot 6">

<img src="screenshot4.png" width="45%" alt="Quantum Automata Screenshot 4">
<img src="screenshot5.png" width="45%" alt="Quantum Automata Screenshot 5">

### Video Demos
- [Quantum Gravity Demo 1](quantum_gravity01.mp4)
- [Quantum Gravity Demo 2](quantum_gravity02.mp4)
- [Quantum Gravity Demo 3](quantum_gravity03.mp4)
- [Quantum Gravity Demo 4](quantum_gravity04.mp4)
- [Quantum Gravity Demo 5](quantum_gravity05.mp4)
- [Quantum Gravity Demo 6](quantum_gravity06.mp4)

## Core Files
- quantum_fields.py – physics engine (wave fields, FFT gravity, fusion, explosions, ψ-wave stack)
- quantum_visualizer.py – real-time interactive visualizer with overlays

