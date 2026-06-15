#!/usr/bin/env python3
"""
Generate HAAS VF-2 Machine Specification JSON
"""

import json
from haas_emulator import HaasVF2Emulator

def main():
    # Create emulator instance (without GUI)
    emulator = HaasVF2Emulator()
    
    # Export the machine specification to JSON
    spec = emulator.get_machine_specification()
    
    with open("haas_vf2_specification.json", "w") as f:
        json.dump(spec, f, indent=2)
    
    print("HAAS VF-2 Machine Specification Generated")
    print("=" * 50)
    print(f"Total Components: {len(spec['components'])}")
    print(f"Work Envelope:")
    print(f"  X: {spec['work_envelope']['x_travel']['min']} to {spec['work_envelope']['x_travel']['max']} mm")
    print(f"  Y: {spec['work_envelope']['y_travel']['min']} to {spec['work_envelope']['y_travel']['max']} mm") 
    print(f"  Z: {spec['work_envelope']['z_travel']['min']} to {spec['work_envelope']['z_travel']['max']} mm")
    print(f"Spindle Max Speed: {spec['spindle_specifications']['max_speed']} RPM")
    
    print("\nComponent Summary:")
    print("-" * 30)
    for comp_id, comp in spec['components'].items():
        rule_count = len(comp['rules']) if comp['rules'] else 0
        print(f"{comp['name']}: {rule_count} rules, Type: {comp['type']}")
    
    return spec

if __name__ == "__main__":
    # Temporarily override the GUI setup to avoid the error
    import sys
    original_init = HaasVF2Emulator.__init__
    
    def init_without_gui(self):
        self.components = {}
        self.machine_state = "STOPPED"
        self.current_program = None
        self.tool_table = {}
        self.initialize_machine_components()
    
    HaasVF2Emulator.__init__ = init_without_gui
    
    spec = main()