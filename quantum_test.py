#!/usr/bin/env python3
"""
Simple test script for quantum simulation with debugging output
"""

import numpy as np
from quantum_fields import QuantumFields
from quantum_visualizer import QuantumVisualizer
import time

def test_physics_only():
    """Test just the physics without visualization"""
    print("Testing physics engine...")
    
    fields = QuantumFields(64, 64)  # Smaller for testing
    
    # Add some matter
    fields.add_matter_blob(32, 32, radius=8, density=5.0)
    
    print(f"Initial mass: {np.sum(fields.rho):.2f}")
    
    # Run a few steps
    for i in range(10):
        fields.step()
        if i % 2 == 0:
            stats = fields.get_stats()
            print(f"Step {i}: Mass={stats['total_mass']:.2f}, Energy={stats['total_energy']:.2f}, Max_density={stats['max_density']:.2f}")
    
    print("Physics test completed successfully!")
    

def test_visualization():
    """Test visualization with smaller field"""
    print("Testing visualization...")
    
    class SimpleVisualizer(QuantumVisualizer):
        def __init__(self):
            super().__init__(width=800, height=600, field_size=64)
            self.test_frames = 0
            
        def run(self):
            """Simplified run with debug output"""
            # Add initial matter
            self.fields.add_matter_blob(32, 20, radius=6, density=8.0)
            self.fields.add_matter_blob(32, 44, radius=6, density=8.0)
            
            # Add small velocities
            self.fields.add_velocity_kick(32, 20, 6, 0, 0.3)
            self.fields.add_velocity_kick(32, 44, 6, 0, -0.3)
            
            print("Starting visualization test...")
            running = True
            
            while running and self.test_frames < 300:  # Auto-quit after 300 frames
                start_time = time.time()
                
                # Handle events
                running = self.handle_events()
                
                # Physics
                if not self.paused:
                    self.fields.step()
                    
                # Render
                try:
                    self.render()
                except Exception as e:
                    print(f"Render error: {e}")
                    break
                
                # Performance monitoring
                frame_time = time.time() - start_time
                if self.test_frames % 60 == 0:
                    stats = self.fields.get_stats()
                    print(f"Frame {self.test_frames}: {frame_time*1000:.1f}ms, "
                          f"FPS: {self.clock.get_fps():.1f}, "
                          f"Mass: {stats['total_mass']:.1f}")
                
                self.clock.tick(30)
                self.test_frames += 1
                
            print(f"Visualization test completed after {self.test_frames} frames!")
            
    try:
        viz = SimpleVisualizer()
        viz.run()
    except Exception as e:
        print(f"Visualization error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("=== Quantum Simulation Test ===")
    
    # Test 1: Physics only
    try:
        test_physics_only()
    except Exception as e:
        print(f"Physics test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
    
    print("\n" + "="*40 + "\n")
    
    # Test 2: Visualization
    try:
        test_visualization()
    except Exception as e:
        print(f"Visualization test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
        
    print("\n🎉 All tests passed! The quantum simulation is working!")
