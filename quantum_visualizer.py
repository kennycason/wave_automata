#!/usr/bin/env python3
"""
Quantum Fields Visualizer
Real-time visualization of the quantum-cellular automation
"""

import pygame
import numpy as np
import colorsys
from quantum_fields import QuantumFields
from typing import Tuple, Optional
import math


class QuantumVisualizer:
    """
    Real-time visualizer for quantum fields simulation
    """
    
    def __init__(self, width: int = 1024, height: int = 768, field_size: int = 128):
        self.screen_width = width
        self.screen_height = height
        self.field_size = field_size
        
        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Quantum-Cellular Automation")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        
        # Initialize physics
        self.fields = QuantumFields(field_size, field_size)
        
        # Visualization settings
        self.zoom = 1.0
        self.pan_x = 0
        self.pan_y = 0
        self.show_mode = 'density'  # 'density', 'energy', 'velocity', 'potential', 'species'
        self.show_vectors = True
        self.show_atoms = True
        self.show_hud = True
        
        # Color schemes
        self.density_colors = self._create_density_colormap()
        self.energy_colors = self._create_energy_colormap()
        self.species_colors = [(128, 64, 192), (255, 128, 64), (255, 255, 128)]  # Purple, Orange, Yellow
        
        # UI state
        self.paused = False
        self.mouse_down = False
        self.mouse_start_pos = (0, 0)
        self.mouse_dragged = False
        
        # Performance tracking
        self.fps_history = []
        self.frame_count = 0
        
    def _create_density_colormap(self, levels: int = 256) -> list:
        """Create cosmic density colormap - black to purple to gold to white"""
        colors = []
        for i in range(levels):
            intensity = i / (levels - 1)
            if intensity < 0.3:
                # Black to deep purple
                t = intensity / 0.3
                r = int(t * 64)
                g = int(t * 0)
                b = int(t * 128)
            elif intensity < 0.6:
                # Deep purple to bright purple/magenta
                t = (intensity - 0.3) / 0.3
                r = int(64 + t * 128)
                g = int(0 + t * 64)
                b = int(128 + t * 127)
            elif intensity < 0.8:
                # Purple/magenta to golden
                t = (intensity - 0.6) / 0.2
                r = int(192 + t * 63)
                g = int(64 + t * 127)
                b = int(255 - t * 155)
            else:
                # Golden to white hot
                t = (intensity - 0.8) / 0.2
                r = int(255)
                g = int(191 + t * 64)
                b = int(100 + t * 155)
            colors.append((r, g, b))
        return colors
        
    def _create_energy_colormap(self, levels: int = 256) -> list:
        """Create red-to-yellow-to-white energy colormap"""
        colors = []
        for i in range(levels):
            intensity = i / (levels - 1)
            # Black to red to yellow to white
            if intensity < 0.33:
                r = int(intensity * 3 * 255)
                g = 0
                b = 0
            elif intensity < 0.66:
                r = 255
                g = int((intensity - 0.33) * 3 * 255)
                b = 0
            else:
                r = 255
                g = 255
                b = int((intensity - 0.66) * 3 * 255)
            colors.append((r, g, b))
        return colors
        
    def field_to_screen(self, fx: int, fy: int) -> Tuple[int, int]:
        """Convert field coordinates to screen coordinates"""
        # Make it fill the full window
        scale_x = self.screen_width / self.field_size * self.zoom
        scale_y = self.screen_height / self.field_size * self.zoom
        sx = int((fx - self.pan_x) * scale_x)
        sy = int((fy - self.pan_y) * scale_y)
        return sx, sy
        
    def screen_to_field(self, sx: int, sy: int) -> Tuple[int, int]:
        """Convert screen coordinates to field coordinates"""
        scale_x = self.screen_width / self.field_size * self.zoom
        scale_y = self.screen_height / self.field_size * self.zoom
        fx = int(sx / scale_x + self.pan_x)
        fy = int(sy / scale_y + self.pan_y)
        return fx, fy
        
    def render_field_as_heatmap(self, field: np.ndarray, colormap: list, max_val: Optional[float] = None):
        """Render a field as a colored heatmap - OPTIMIZED VERSION"""
        if max_val is None:
            max_val = np.max(field) if np.max(field) > 0 else 1.0
            
        # Normalize field to 0-255
        normalized = np.clip(field / max_val * 255, 0, 255).astype(np.uint8)
        
        # Convert colormap to numpy array for vectorized operations
        colormap_array = np.array(colormap, dtype=np.uint8)
        
        # Use advanced indexing to map all colors at once
        colored_field = colormap_array[normalized]
        
        # Convert to pygame surface using surfarray (much faster)
        field_surface = pygame.surfarray.make_surface(colored_field.swapaxes(0, 1))
        
        # Scale to fill full window (separate x and y scaling)
        scaled_width = int(self.screen_width * self.zoom)
        scaled_height = int(self.screen_height * self.zoom)
        
        if scaled_width > 0 and scaled_height > 0:
            scaled_surface = pygame.transform.scale(field_surface, (scaled_width, scaled_height))
            
            # Position based on pan
            pos_x = -int(self.pan_x * self.screen_width / self.field_size * self.zoom)
            pos_y = -int(self.pan_y * self.screen_height / self.field_size * self.zoom)
            
            self.screen.blit(scaled_surface, (pos_x, pos_y))
        
    def render_velocity_vectors(self, skip: int = 8):
        """Render velocity field as arrows"""
        if not self.show_vectors:
            return
            
        # Use separate x,y scaling to match the field visualization
        scale_x = self.screen_width / self.field_size * self.zoom
        scale_y = self.screen_height / self.field_size * self.zoom
        
        for y in range(0, self.field_size, skip):
            for x in range(0, self.field_size, skip):
                vx = self.fields.vx[y, x]
                vy = self.fields.vy[y, x]
                
                # Skip if velocity is too small
                vel_mag = math.sqrt(vx*vx + vy*vy)
                if vel_mag < 0.1:
                    continue
                    
                # Convert to screen coords
                sx, sy = self.field_to_screen(x, y)
                
                # Skip if off screen
                if sx < 0 or sx >= self.screen_width or sy < 0 or sy >= self.screen_height:
                    continue
                    
                # Draw arrow - scale arrow components with the screen scaling
                arrow_length = min(vel_mag * 5, 20)
                end_x = sx + int(vx / vel_mag * arrow_length * scale_x / min(scale_x, scale_y))
                end_y = sy + int(vy / vel_mag * arrow_length * scale_y / min(scale_x, scale_y))
                
                # Color based on velocity magnitude
                color_intensity = min(vel_mag * 50, 255)
                color = (255, 255 - int(color_intensity), 255 - int(color_intensity))
                
                pygame.draw.line(self.screen, color, (sx, sy), (end_x, end_y), 2)
                
    def find_atoms(self, threshold: float = 1.0) -> list:
        """Find connected components of high density (atoms) - OPTIMIZED VERSION"""
        # Only run atom detection every few frames to avoid performance hit
        if not hasattr(self, '_atom_cache_frame'):
            self._atom_cache_frame = 0
            self._cached_atoms = []
            
        # Update atoms every 10 frames only
        if self.frame_count % 10 != 0:
            return self._cached_atoms
        
        atoms = []
        
        # Use scipy for connected components (much faster)
        from scipy import ndimage
        
        # Create binary mask of high density regions
        high_density = self.fields.rho >= threshold
        
        # Find connected components
        labeled, num_features = ndimage.label(high_density)
        
        # Process each component
        for i in range(1, num_features + 1):
            component_mask = labeled == i
            
            # Skip tiny components
            if np.sum(component_mask) < 5:
                continue
                
            # Calculate properties
            indices = np.where(component_mask)
            ys, xs = indices
            
            # Center of mass
            masses = self.fields.rho[component_mask]
            total_mass = np.sum(masses)
            total_energy = np.sum(self.fields.energy[component_mask])
            
            if total_mass > 0:
                cx = np.average(xs, weights=masses)
                cy = np.average(ys, weights=masses)
                
                # Dominant species
                species_values = self.fields.species[component_mask]
                dominant_species = int(np.median(species_values))
                
                atoms.append({
                    'center': (cx, cy),
                    'mass': total_mass,
                    'energy': total_energy,
                    'species': dominant_species,
                    'size': len(xs)
                })
        
        # Cache the result
        self._cached_atoms = atoms
        return atoms
        
    def render_atoms(self):
        """Render atoms as colored circles"""
        if not self.show_atoms:
            return
            
        atoms = self.find_atoms(threshold=2.0)
        
        for atom in atoms:
            cx, cy = atom['center']
            sx, sy = self.field_to_screen(int(cx), int(cy))
            
            # Skip if off screen
            if sx < 0 or sx >= self.screen_width or sy < 0 or sy >= self.screen_height:
                continue
                
            # Size based on mass
            radius = max(3, min(int(math.sqrt(atom['mass']) * 2), 15))
            
            # Color based on species
            color = self.species_colors[atom['species']]
            
            # Add energy glow
            if atom['energy'] > 1.0:
                glow_radius = radius + int(atom['energy'] * 0.5)
                glow_color = (255, 255, 100, 100)  # Yellow glow
                # Note: pygame doesn't support alpha blending easily, so we'll just use a lighter color
                pygame.draw.circle(self.screen, (255, 255, 200), (sx, sy), glow_radius, 2)
                
            pygame.draw.circle(self.screen, color, (sx, sy), radius)
            pygame.draw.circle(self.screen, (255, 255, 255), (sx, sy), radius, 1)
            
    def render_ui(self):
        """Render UI elements and statistics"""
        if not self.show_hud:
            return
            
        stats = self.fields.get_stats()
        
        # Statistics
        y_offset = 20
        seed_text = f"Seed: {getattr(self, 'current_seed', 'N/A')}"
        texts = [
            seed_text,
            f"Cosmic Age: {stats['cycle_count']} cycles",
            f"Mode: {self.show_mode} (M to cycle)",
            f"Zoom: {self.zoom:.2f} (mouse wheel)",
            f"Mass: {stats['total_mass']:.1f}",
            f"Energy: {stats['total_energy']:.1f}",
            f"Fusions: {stats['fusion_events']}",
            f"Max Density: {stats['max_density']:.2f}",
            f"Max Velocity: {stats['max_velocity']:.2f}",
            f"Species: {stats['species_counts']}",
            "",
            "Controls:",
            "SPACE: Pause/Resume",
            "R: Reset simulation",
            "Click: Add matter blob",
            "V: Toggle vectors",
            "A: Toggle atoms",
            "H: Toggle HUD",
        ]
        
        # Calculate proper background height based on text count
        text_height = len(texts) * 20 + 20  # 20px per line + 20px padding
        
        # Background for text with proper height
        ui_bg = pygame.Surface((300, text_height))
        ui_bg.set_alpha(200)
        ui_bg.fill((0, 0, 0))
        self.screen.blit(ui_bg, (10, 10))
        
        for text in texts:
            if text:
                surface = self.font.render(text, True, (255, 255, 255))
                self.screen.blit(surface, (20, y_offset))
            y_offset += 20
            
    def handle_events(self) -> bool:
        """Handle pygame events. Returns False if should quit."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_r:
                    self.fields.reset()
                    # Generate new random seed and setup
                    import random
                    import time
                    seed = int(time.time() * 1000) % 1000000
                    random.seed(seed)
                    self.current_seed = seed
                    self.setup_random_initial_conditions()
                    print(f"🔄 Reset with new seed: {seed}")
                elif event.key == pygame.K_m:
                    modes = ['density', 'energy', 'velocity', 'potential', 'species']
                    current_idx = modes.index(self.show_mode)
                    self.show_mode = modes[(current_idx + 1) % len(modes)]
                elif event.key == pygame.K_v:
                    self.show_vectors = not self.show_vectors
                elif event.key == pygame.K_a:
                    self.show_atoms = not self.show_atoms
                elif event.key == pygame.K_h:
                    self.show_hud = not self.show_hud
                    
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self.mouse_down = True
                    self.mouse_start_pos = event.pos
                    self.mouse_dragged = False
                        
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    # Only add matter if we didn't drag (it was a pure click)
                    if not self.mouse_dragged:
                        fx, fy = self.screen_to_field(event.pos[0], event.pos[1])
                        if 0 <= fx < self.field_size and 0 <= fy < self.field_size:
                            self.fields.add_matter_blob(fx, fy, radius=8, density=10.0)
                    
                    self.mouse_down = False
                    self.mouse_dragged = False
                    
            elif event.type == pygame.MOUSEWHEEL:
                # Zoom
                zoom_factor = 1.1 if event.y > 0 else 1/1.1
                self.zoom *= zoom_factor
                self.zoom = max(0.1, min(self.zoom, 5.0))
                
            elif event.type == pygame.MOUSEMOTION:
                if self.mouse_down:
                    # Check if we've moved enough to consider this a drag
                    current_pos = event.pos
                    start_x, start_y = self.mouse_start_pos
                    drag_distance = ((current_pos[0] - start_x) ** 2 + (current_pos[1] - start_y) ** 2) ** 0.5
                    
                    if drag_distance > 5:  # 5 pixel threshold to distinguish click from drag
                        self.mouse_dragged = True
                    
                    # Pan view when dragging
                    if self.mouse_dragged:
                        dx = event.rel[0] / self.zoom
                        dy = event.rel[1] / self.zoom
                        self.pan_x -= dx * 0.1
                        self.pan_y -= dy * 0.1
                    
        return True
        
    def render(self):
        """Render the current frame"""
        self.screen.fill((0, 0, 0))  # Black space background
        
        # Render field based on current mode
        if self.show_mode == 'density':
            effective_rho = self.fields.rho * self.fields.species_mass[self.fields.species]
            self.render_field_as_heatmap(effective_rho, self.density_colors)
        elif self.show_mode == 'energy':
            self.render_field_as_heatmap(self.fields.energy, self.energy_colors)
        elif self.show_mode == 'velocity':
            vel_mag = np.sqrt(self.fields.vx**2 + self.fields.vy**2)
            self.render_field_as_heatmap(vel_mag, self.energy_colors)
        elif self.show_mode == 'potential':
            # Normalize potential for visualization
            phi_norm = self.fields.phi - np.min(self.fields.phi)
            self.render_field_as_heatmap(phi_norm, self.density_colors)
        elif self.show_mode == 'species':
            self.render_field_as_heatmap(self.fields.species.astype(float), 
                                       [(0,0,0)] * 85 + [(100,100,255)] * 85 + [(255,100,100)] * 86)
        
        # Render overlays
        self.render_velocity_vectors()
        self.render_atoms()
        self.render_ui()
        
        pygame.display.flip()
        
    def run(self):
        """Main simulation loop"""
        running = True
        
        # Generate random seed for this simulation
        import random
        import time
        seed = int(time.time() * 1000) % 1000000  # 6-digit seed
        random.seed(seed)
        print(f"🌌 Simulation seed: {seed}")
        print(f"   Share this seed to recreate this exact pattern!")
        
        # Random initial conditions based on seed
        self.setup_random_initial_conditions()
        
        # Store seed for display
        self.current_seed = seed
        
        while running:
            # Handle events
            running = self.handle_events()
            
            # Update physics (unless paused)
            if not self.paused:
                self.fields.step()
                
            # Render
            self.render()
            
            # Maintain framerate (reduced for stability)
            self.clock.tick(30)
            
            # Track performance
            self.frame_count += 1
            if self.frame_count % 60 == 0:
                fps = self.clock.get_fps()
                self.fps_history.append(fps)
                if len(self.fps_history) > 10:
                    self.fps_history.pop(0)
                    
        pygame.quit()
        
    def setup_random_initial_conditions(self):
        """Setup random initial matter and velocities"""
        import random
        
        # Random number of matter blobs (2-4 for interesting interactions)
        num_blobs = random.randint(2, 4)
        
        # Keep track of blob positions to ensure they're spread out
        blob_positions = []
        
        for i in range(num_blobs):
            # Try to find a good position that's not too close to existing blobs
            attempts = 0
            while attempts < 20:  # Prevent infinite loop
                x = random.randint(20, self.field_size - 20)
                y = random.randint(20, self.field_size - 20)
                
                # Check if this position is far enough from existing blobs
                min_distance = 30  # Minimum distance between blob centers
                valid_position = True
                for existing_x, existing_y in blob_positions:
                    distance = ((x - existing_x)**2 + (y - existing_y)**2)**0.5
                    if distance < min_distance:
                        valid_position = False
                        break
                
                if valid_position:
                    break
                attempts += 1
            
            # Add the blob
            radius = random.randint(12, 20)
            density = random.uniform(6.0, 12.0)
            self.fields.add_matter_blob(x, y, radius=radius, density=density)
            blob_positions.append((x, y))
            
            # Add random initial velocity
            max_vel = 1.0
            vx = random.uniform(-max_vel, max_vel)
            vy = random.uniform(-max_vel, max_vel)
            self.fields.add_velocity_kick(x, y, radius, vx, vy)
            
        print(f"   Created {num_blobs} matter blobs with random properties")

if __name__ == "__main__":
    import sys
    
    # Check for seed argument
    seed = None
    if len(sys.argv) > 1:
        try:
            seed = int(sys.argv[1])
            print(f"🎯 Using specified seed: {seed}")
        except ValueError:
            print(f"❌ Invalid seed '{sys.argv[1]}', using random seed")
    
    visualizer = QuantumVisualizer()
    
    # Override random seed if specified
    if seed is not None:
        import random
        random.seed(seed)
        visualizer.current_seed = seed
        print(f"🌌 Simulation seed: {seed}")
        print(f"   Share this seed to recreate this exact pattern!")
        visualizer.setup_random_initial_conditions()
        
        # Start main loop without calling run's initialization
        running = True
        while running:
            running = visualizer.handle_events()
            if not visualizer.paused:
                visualizer.fields.step()
            visualizer.render()
            visualizer.clock.tick(30)
            visualizer.frame_count += 1
            if visualizer.frame_count % 60 == 0:
                fps = visualizer.clock.get_fps()
                visualizer.fps_history.append(fps)
                if len(visualizer.fps_history) > 10:
                    visualizer.fps_history.pop(0)
        pygame.quit()
    else:
        visualizer.run()

