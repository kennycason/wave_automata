#!/usr/bin/env python3
"""
Quantum-Cellular Automation Engine
Core field physics simulation with wave-based computation
"""

import numpy as np
from scipy import ndimage
from scipy.fft import fft2, ifft2, fftfreq
import pygame
import time
from typing import Tuple, Optional
import math


class QuantumFields:
    """
    Core physics engine using continuous fields with local operations.
    
    Fields:
    - ρ (rho): mass/matter density
    - v: velocity field (2D vector: vx, vy) 
    - φ (phi): gravitational potential
    - E: released energy from fusion events
    - species: matter type at each point (0=basic, 1=fused, 2=super-fused)
    """
    
    def __init__(self, width: int = 256, height: int = 256, dx: float = 1.0):
        self.width = width
        self.height = height
        self.dx = dx  # spatial resolution
        self.dt = 0.01  # time step
        
        # Physical constants (ORIGINAL WORKING VALUES)
        self.G = 0.1  # gravitational constant 
        self.rho_fuse_threshold = 5.0  # density needed for fusion
        self.compression_threshold = 0.1  # velocity divergence for fusion
        self.fusion_energy_release = 10.0  # energy released per fusion
        self.energy_decay = 0.85  # energy decay per timestep
        self.explosion_strength = 1.0  # how much energy pushes matter
        self.diffusion_rate = 0.01  # energy diffusion
        self.velocity_damping = 0.98  # velocity damping to prevent runaway
        
        # Closed system parameters - REMOVED ENTIRELY
        # self.max_total_energy = 50000.0  
        # self.energy_cap_per_cell = 500.0  
        # self.energy_dissipation_rate = 0.001
        
        # Noise for organic behavior
        self.noise_scale = 0.01
        
        # Local supernova parameters - realistic cluster explosions
        self.local_density_threshold = 100.0     # local density that triggers cluster supernova
        self.local_energy_threshold = 1500.0     # local energy that triggers cluster supernova  
        self.supernova_radius = 25                # radius of supernova explosion effect
        self.big_bang_redistribution = 0.8       # fraction of matter redistributed
        self.big_bang_velocity_boost = 10.0      # initial explosion velocity
        self.cosmic_reset_cooling = 0.05         # energy retained after reset
        self.cycle_count = 0                     # track cosmic cycles
        
        # Initialize fields
        self.rho = np.zeros((height, width), dtype=np.float32)
        self.vx = np.zeros((height, width), dtype=np.float32) 
        self.vy = np.zeros((height, width), dtype=np.float32)
        self.phi = np.zeros((height, width), dtype=np.float32)
        self.energy = np.zeros((height, width), dtype=np.float32)
        self.species = np.zeros((height, width), dtype=np.int32)
        
        # Species properties [basic, fused, super-fused] - ORIGINAL
        self.species_mass = np.array([1.0, 3.0, 8.0])
        self.species_fusion_threshold = np.array([5.0, 15.0, 50.0])
        self.species_energy_release = np.array([10.0, 30.0, 100.0])
        
        # FFT wave numbers for Poisson solver
        self._setup_fft_wavenumbers()
        
        # Statistics
        self.total_energy = 0.0
        self.total_mass = 0.0
        self.fusion_events = 0
        
    def _setup_fft_wavenumbers(self):
        """Setup wavenumbers for FFT-based Poisson solver"""
        kx = fftfreq(self.width, d=self.dx) * 2 * np.pi
        ky = fftfreq(self.height, d=self.dx) * 2 * np.pi
        
        # Create 2D wavenumber grids
        self.kx_grid, self.ky_grid = np.meshgrid(kx, ky)
        self.k_squared = self.kx_grid**2 + self.ky_grid**2
        
        # Avoid division by zero at k=0 (DC component)
        self.k_squared[0, 0] = 1.0
        
    def solve_poisson_fft(self, source: np.ndarray) -> np.ndarray:
        """
        Solve Poisson equation ∇²φ = source using FFT
        For gravity: ∇²φ = 4πGρ
        """
        # Forward FFT
        source_fft = fft2(source)
        
        # Solve in frequency domain: φ̂ = ŝ / k²
        phi_fft = source_fft / self.k_squared
        phi_fft[0, 0] = 0  # Set DC component to zero
        
        # Inverse FFT to get φ
        phi = np.real(ifft2(phi_fft))
        return phi
        
    def gradient(self, field: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Compute gradient using central differences with periodic BC"""
        # Use numpy gradient with periodic boundary conditions
        grad_y, grad_x = np.gradient(field, self.dx)
        return grad_x, grad_y
        
    def divergence(self, vx: np.ndarray, vy: np.ndarray) -> np.ndarray:
        """Compute divergence ∇·v"""
        dvx_dx = np.gradient(vx, self.dx, axis=1)
        dvy_dy = np.gradient(vy, self.dx, axis=0)
        return dvx_dx + dvy_dy
        
    def advect_field(self, field: np.ndarray, vx: np.ndarray, vy: np.ndarray) -> np.ndarray:
        """
        Advect field using semi-Lagrangian method
        field(t+dt) = field(x - v*dt, t)
        """
        # Create coordinate grids
        y_coords, x_coords = np.mgrid[0:self.height, 0:self.width]
        
        # Trace back to find where particles came from
        x_back = x_coords - vx * self.dt / self.dx
        y_back = y_coords - vy * self.dt / self.dx
        
        # Handle periodic boundaries
        x_back = x_back % self.width
        y_back = y_back % self.height
        
        # Interpolate field values at back-traced positions
        advected = ndimage.map_coordinates(
            field, [y_back, x_back], 
            order=1, mode='wrap', prefilter=False
        )
        
        return advected
        
    def apply_fusion(self):
        """Apply fusion rules where conditions are met - OPTIMIZED"""
        # Skip expensive fusion calculation most of the time
        if np.max(self.rho) < 2.0:  # Quick bailout if density is too low
            return
            
        # Get effective density based on species mass
        effective_rho = self.rho * self.species_mass[self.species]
        
        # Compute compression (negative divergence = compression)
        div_v = self.divergence(self.vx, self.vy)
        compression = -div_v
        
        # Simplified noise (less expensive)
        noise_factor = 1.0 + self.noise_scale * np.random.randn(*self.rho.shape)
        rho_threshold = self.species_fusion_threshold[self.species] * noise_factor
        
        # Find fusion candidates
        fusion_mask = (effective_rho > rho_threshold) & (compression > self.compression_threshold)
        
        if np.any(fusion_mask):
            # Count fusion events
            self.fusion_events += np.sum(fusion_mask)
            
            # Energy release based on species
            energy_release = self.species_energy_release[self.species] * fusion_mask
            
            # Consume matter (convert to energy)
            fusion_rate = 0.3  # fraction of matter converted
            consumed_mass = self.rho * fusion_mask * fusion_rate
            
            # Update fields with energy conservation
            self.rho -= consumed_mass
            
            # Update fields
            self.energy += energy_release * consumed_mass
            
            # Evolve species (basic -> fused -> super-fused)
            species_evolution = fusion_mask.astype(int)
            self.species = np.minimum(self.species + species_evolution, 2)
            
    def diffuse_energy(self):
        """Diffuse energy field"""
        # Simple diffusion using convolution
        kernel = np.array([[0.05, 0.1, 0.05],
                          [0.1,  0.6, 0.1],
                          [0.05, 0.1, 0.05]])
        
        self.energy = ndimage.convolve(self.energy, kernel, mode='wrap')
        
    def check_cosmic_cycle(self):
        """Check for local cluster supernova conditions"""
        # Find locations where density or energy is critically high
        high_density_mask = self.rho > self.local_density_threshold
        high_energy_mask = self.energy > self.local_energy_threshold
        
        # Combine conditions - either high density OR high energy can trigger supernova
        supernova_mask = high_density_mask | high_energy_mask
        
        if np.any(supernova_mask):
            self.trigger_local_supernovas(supernova_mask)
    
    def trigger_local_supernovas(self, supernova_mask):
        """Trigger local supernovas at high-density/energy locations"""
        # Find individual supernova centers using connected components
        from scipy import ndimage
        labeled_regions, num_supernovas = ndimage.label(supernova_mask)
        
        if num_supernovas > 0:
            print(f"💥 {num_supernovas} Local Supernova{'s' if num_supernovas > 1 else ''}! Local stellar explosions...")
            
            for i in range(1, num_supernovas + 1):
                region_mask = (labeled_regions == i)
                
                # Find center of this supernova region
                y_coords, x_coords = np.where(region_mask)
                if len(x_coords) == 0:
                    continue
                    
                center_x = int(np.mean(x_coords))
                center_y = int(np.mean(y_coords))
                
                # Create explosion effect in a radius around the center
                yy, xx = np.ogrid[0:self.height, 0:self.width]
                explosion_mask = (xx - center_x)**2 + (yy - center_y)**2 <= self.supernova_radius**2
                
                # Store energy before explosion for momentum calculation
                explosion_energy = np.sum(self.energy[explosion_mask])
                explosion_mass = np.sum(self.rho[explosion_mask])
                
                if explosion_energy > 0 or explosion_mass > 0:
                    # Create radial explosion velocity
                    for y in range(max(0, center_y - self.supernova_radius), 
                                 min(self.height, center_y + self.supernova_radius + 1)):
                        for x in range(max(0, center_x - self.supernova_radius), 
                                     min(self.width, center_x + self.supernova_radius + 1)):
                            dx = x - center_x
                            dy = y - center_y
                            distance = np.sqrt(dx*dx + dy*dy)
                            
                            if distance <= self.supernova_radius and distance > 0:
                                # Explosion strength decreases with distance
                                explosion_strength = (self.supernova_radius - distance) / self.supernova_radius
                                explosion_velocity = explosion_strength * 15.0  # Base explosion speed
                                
                                # Add radial velocity
                                self.vx[y, x] += (dx / distance) * explosion_velocity
                                self.vy[y, x] += (dy / distance) * explosion_velocity
                    
                    # Convert some dense matter to energy (fusion -> explosion)
                    conversion_rate = 0.4
                    converted_mass = self.rho[explosion_mask] * conversion_rate
                    self.energy[explosion_mask] += converted_mass * 50.0  # E=mc² style conversion
                    self.rho[explosion_mask] *= (1 - conversion_rate)  # Reduce remaining matter
                    
                    # Reset species in explosion zone (matter gets recycled)
                    reset_chance = 0.7
                    reset_mask = np.random.random(explosion_mask.shape) < reset_chance
                    combined_mask = explosion_mask & reset_mask
                    self.species[combined_mask] = 0  # Back to basic matter
        
    def step(self):
        """Advance simulation by one timestep"""
        # 1. Solve for gravitational potential: ∇²φ = 4πGρ
        effective_rho = self.rho * self.species_mass[self.species]
        rho_source = 4 * np.pi * self.G * effective_rho
        self.phi = self.solve_poisson_fft(rho_source)
        
        # 2. Compute gravitational acceleration: a = -∇φ
        ax, ay = self.gradient(self.phi)
        ax *= -1
        ay *= -1
        
        # 3. Add energy pressure: a += β∇E (explosion force)
        ex, ey = self.gradient(self.energy)
        ax += self.explosion_strength * ex
        ay += self.explosion_strength * ey
        
        # 4. Update velocity: v += a*dt (with damping for stability)
        self.vx = (self.vx + ax * self.dt) * self.velocity_damping
        self.vy = (self.vy + ay * self.dt) * self.velocity_damping
        
        # 5. Apply fusion rules
        self.apply_fusion()
        
        # 6. Advect matter density (with mass conservation)
        old_mass = np.sum(self.rho)
        self.rho = self.advect_field(self.rho, self.vx, self.vy)
        
        # Renormalize to conserve mass (prevent runaway growth)
        new_mass = np.sum(self.rho)
        if new_mass > 0 and old_mass > 0:
            self.rho *= old_mass / new_mass
        
        # 7. Advect species field
        species_float = self.species.astype(np.float32)
        species_advected = self.advect_field(species_float, self.vx, self.vy)
        self.species = np.round(species_advected).astype(np.int32)
        self.species = np.clip(self.species, 0, 2)
        
        # 8. Diffuse and decay energy
        self.diffuse_energy()
        self.energy *= self.energy_decay
        
        # 8.5. Check for cosmic cycle (Big Bang/Big Crunch)
        self.check_cosmic_cycle()
        
        # 9. Update statistics and diagnostics
        self.total_mass = np.sum(self.rho)
        self.total_energy = np.sum(self.energy)
        
        # Remove diagnostic logging entirely
        
    def add_matter_blob(self, x: int, y: int, radius: int = 10, density: float = 8.0):
        """Add a blob of matter at specified location"""
        # Create circular mask
        yy, xx = np.ogrid[0:self.height, 0:self.width]
        mask = (xx - x)**2 + (yy - y)**2 <= radius**2
        
        # Add matter
        self.rho[mask] += density
        
    def add_velocity_kick(self, x: int, y: int, radius: int, vx: float, vy: float):
        """Add velocity to a region"""
        yy, xx = np.ogrid[0:self.height, 0:self.width]
        mask = (xx - x)**2 + (yy - y)**2 <= radius**2
        
        self.vx[mask] += vx
        self.vy[mask] += vy
        
    def get_stats(self) -> dict:
        """Get simulation statistics"""
        return {
            'total_mass': self.total_mass,
            'total_energy': self.total_energy,
            'fusion_events': self.fusion_events,
            'max_density': np.max(self.rho),
            'max_velocity': np.max(np.sqrt(self.vx**2 + self.vy**2)),
            'species_counts': [np.sum(self.species == i) for i in range(3)],
            'cycle_count': self.cycle_count
        }
        
    def reset(self):
        """Reset all fields to zero"""
        self.rho.fill(0)
        self.vx.fill(0)
        self.vy.fill(0)
        self.phi.fill(0)
        self.energy.fill(0)
        self.species.fill(0)
        self.fusion_events = 0

