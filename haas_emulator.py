#!/usr/bin/env python3
"""
HAAS 3-Axis CNC Machine Emulator
Comprehensive emulation of HAAS VF-2 3-axis vertical machining center
"""

import json
import math
import tkinter as tk
from tkinter import ttk, Canvas
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple, Optional
from enum import Enum
import threading
import time

class ComponentType(Enum):
    STRUCTURAL = "structural"
    MOVABLE = "movable"
    SPINDLE = "spindle"
    TOOL = "tool"
    SAFETY = "safety"

@dataclass
class Position:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

@dataclass
class Rotation:
    rx: float = 0.0  # Rotation around X axis (degrees)
    ry: float = 0.0  # Rotation around Y axis (degrees)
    rz: float = 0.0  # Rotation around Z axis (degrees)

@dataclass
class TravelLimits:
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float
    z_max: float

@dataclass
class ComponentRule:
    rule_id: str
    description: str
    constraint_type: str  # position, velocity, acceleration, safety
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    dependent_components: List[str] = None

@dataclass
class MachineComponent:
    name: str
    component_type: ComponentType
    position: Position
    rotation: Rotation
    travel_limits: Optional[TravelLimits] = None
    current_velocity: Position = None
    max_velocity: Position = None
    rules: List[ComponentRule] = None
    visible: bool = True
    parent_component: Optional[str] = None
    children_components: List[str] = None

class HaasVF2Emulator:
    """HAAS VF-2 3-Axis Vertical Machining Center Emulator"""
    
    def __init__(self):
        self.components = {}
        self.machine_state = "STOPPED"  # STOPPED, RUNNING, PAUSED, ALARM
        self.current_program = None
        self.tool_table = {}
        self.initialize_machine_components()
        
        # GUI
        self.root = tk.Tk()
        self.root.title("HAAS VF-2 3-Axis Emulator")
        self.root.geometry("1200x800")
        self.setup_gui()
        
    def initialize_machine_components(self):
        """Initialize all machine components with precise specifications"""
        
        # Base/Column (Structural)
        self.components["base"] = MachineComponent(
            name="Machine Base",
            component_type=ComponentType.STRUCTURAL,
            position=Position(0, 0, 0),
            rotation=Rotation(0, 0, 0),
            visible=True,
            children_components=["column", "table"],
            rules=[
                ComponentRule("BASE_001", "Base must remain stationary", "position", 0, 0),
                ComponentRule("BASE_002", "Base supports maximum 5000kg load", "safety", 0, 5000),
                ComponentRule("BASE_003", "Base temperature must stay below 40°C", "safety", -20, 40)
            ]
        )
        
        # Column (Structural)
        self.components["column"] = MachineComponent(
            name="Machine Column",
            component_type=ComponentType.STRUCTURAL,
            position=Position(0, -600, 800),  # Behind table, elevated
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="base",
            children_components=["z_axis_carriage"],
            rules=[
                ComponentRule("COL_001", "Column must remain vertical", "position", 0, 0),
                ComponentRule("COL_002", "Column rigidity must support 2000kg", "safety", 0, 2000),
                ComponentRule("COL_003", "Column vibration must stay below 5μm", "safety", 0, 5)
            ]
        )
        
        # Worktable (Movable - Y Axis)
        self.components["table"] = MachineComponent(
            name="Worktable (Y-Axis)",
            component_type=ComponentType.MOVABLE,
            position=Position(0, 0, 150),  # Table height
            rotation=Rotation(0, 0, 0),
            travel_limits=TravelLimits(-254, 254, -762, 762, 150, 150),  # Y travel ±30", table at fixed Z
            current_velocity=Position(0, 0, 0),
            max_velocity=Position(0, 762, 0),  # 30 in/min in Y
            visible=True,
            parent_component="base",
            children_components=["workpiece", "vise"],
            rules=[
                ComponentRule("TBL_001", "Y-axis travel limited to ±762mm (±30in)", "position", -762, 762),
                ComponentRule("TBL_002", "Y-axis velocity limited to 762mm/min", "velocity", 0, 762),
                ComponentRule("TBL_003", "Table load capacity 680kg (1500lbs)", "safety", 0, 680)
            ]
        )
        
        # Z-Axis Carriage (Movable)
        self.components["z_axis_carriage"] = MachineComponent(
            name="Z-Axis Carriage",
            component_type=ComponentType.MOVABLE,
            position=Position(0, -500, 800),
            rotation=Rotation(0, 0, 0),
            travel_limits=TravelLimits(0, 0, -500, -500, 150, 660),  # Z travel 20" (508mm)
            current_velocity=Position(0, 0, 0),
            max_velocity=Position(0, 0, 508),  # 20 in/min in Z
            visible=True,
            parent_component="column",
            children_components=["x_axis_carriage"],
            rules=[
                ComponentRule("ZAX_001", "Z-axis travel limited to 508mm (20in)", "position", 150, 660),
                ComponentRule("ZAX_002", "Z-axis velocity limited to 508mm/min", "velocity", 0, 508),
                ComponentRule("ZAX_003", "Z-axis must not crash into table", "safety", 160, 660)
            ]
        )
        
        # X-Axis Carriage (Movable)
        self.components["x_axis_carriage"] = MachineComponent(
            name="X-Axis Carriage",
            component_type=ComponentType.MOVABLE,
            position=Position(0, -500, 400),
            rotation=Rotation(0, 0, 0),
            travel_limits=TravelLimits(-406, 406, -500, -500, 400, 400),  # X travel ±16" (±406mm)
            current_velocity=Position(0, 0, 0),
            max_velocity=Position(406, 0, 0),  # 16 in/min in X
            visible=True,
            parent_component="z_axis_carriage",
            children_components=["spindle_head"],
            rules=[
                ComponentRule("XAX_001", "X-axis travel limited to ±406mm (±16in)", "position", -406, 406),
                ComponentRule("XAX_002", "X-axis velocity limited to 406mm/min", "velocity", 0, 406),
                ComponentRule("XAX_003", "X-axis must maintain clearance from workpiece", "safety", -400, 400)
            ]
        )
        
        # Spindle Head
        self.components["spindle_head"] = MachineComponent(
            name="Spindle Head",
            component_type=ComponentType.SPINDLE,
            position=Position(0, -500, 350),
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="x_axis_carriage",
            children_components=["spindle", "tool_holder"],
            rules=[
                ComponentRule("SPH_001", "Spindle head must remain perpendicular to table", "position", 0, 0),
                ComponentRule("SPH_002", "Spindle head cooling must maintain <60°C", "safety", 20, 60),
                ComponentRule("SPH_003", "Spindle head vibration <10μm", "safety", 0, 10)
            ]
        )
        
        # Main Spindle
        self.components["spindle"] = MachineComponent(
            name="Main Spindle",
            component_type=ComponentType.SPINDLE,
            position=Position(0, -500, 300),
            rotation=Rotation(0, 0, 0),  # RZ will be spindle rotation
            visible=True,
            parent_component="spindle_head",
            children_components=["tool_holder"],
            rules=[
                ComponentRule("SPN_001", "Spindle speed limited to 8100 RPM", "velocity", 0, 8100),
                ComponentRule("SPN_002", "Spindle torque limited to 250 Nm", "safety", 0, 250),
                ComponentRule("SPN_003", "Spindle must stop before tool change", "safety", 0, 0)
            ]
        )
        
        # Tool Holder (CAT40)
        self.components["tool_holder"] = MachineComponent(
            name="CAT40 Tool Holder",
            component_type=ComponentType.TOOL,
            position=Position(0, -500, 280),
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="spindle",
            children_components=["cutting_tool"],
            rules=[
                ComponentRule("TLH_001", "Tool holder must be properly seated", "safety", 0, 1),
                ComponentRule("TLH_002", "Tool holder torque must be 147 Nm", "safety", 147, 147),
                ComponentRule("TLH_003", "Tool holder runout <0.005mm", "safety", 0, 0.005)
            ]
        )
        
        # Cutting Tool
        self.components["cutting_tool"] = MachineComponent(
            name="End Mill (Current Tool)",
            component_type=ComponentType.TOOL,
            position=Position(0, -500, 220),  # Tool extends 60mm from holder
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="tool_holder",
            rules=[
                ComponentRule("CTL_001", "Tool length must be measured and compensated", "position", 0, 300),
                ComponentRule("CTL_002", "Tool diameter must be compensated", "position", 0, 25),
                ComponentRule("CTL_003", "Tool condition monitored for wear", "safety", 0, 1)
            ]
        )
        
        # Workpiece
        self.components["workpiece"] = MachineComponent(
            name="Workpiece",
            component_type=ComponentType.STRUCTURAL,
            position=Position(0, 0, 200),  # On table surface
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="table",
            rules=[
                ComponentRule("WPO_001", "Workpiece must be properly secured", "safety", 0, 1),
                ComponentRule("WPO_002", "Workpiece dimensions within work envelope", "position", -300, 300),
                ComponentRule("WPO_003", "Workpiece material properties defined", "safety", 0, 1)
            ]
        )
        
        # Machine Vise
        self.components["vise"] = MachineComponent(
            name="Machine Vise",
            component_type=ComponentType.STRUCTURAL,
            position=Position(0, 0, 175),  # On table
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="table",
            rules=[
                ComponentRule("VSE_001", "Vise jaw pressure 1000-5000N", "safety", 1000, 5000),
                ComponentRule("VSE_002", "Vise must be parallel to axis ±0.01mm", "position", -0.01, 0.01),
                ComponentRule("VSE_003", "Vise opening limited to 150mm", "position", 0, 150)
            ]
        )
        
        # Safety Doors
        self.components["safety_door"] = MachineComponent(
            name="Safety Door",
            component_type=ComponentType.SAFETY,
            position=Position(500, 0, 400),  # Side of machine
            rotation=Rotation(0, 0, 0),  # RZ=0 closed, RZ=90 open
            visible=True,
            parent_component="base",
            rules=[
                ComponentRule("SFD_001", "Door must be closed during machining", "safety", 0, 0),
                ComponentRule("SFD_002", "Door opening angle limited to 90°", "position", 0, 90),
                ComponentRule("SFD_003", "Door interlock must be functional", "safety", 0, 1)
            ]
        )
        
        # Coolant System
        self.components["coolant_system"] = MachineComponent(
            name="Coolant System",
            component_type=ComponentType.STRUCTURAL,
            position=Position(-400, -200, 100),
            rotation=Rotation(0, 0, 0),
            visible=True,
            parent_component="base",
            rules=[
                ComponentRule("CLS_001", "Coolant pressure 1-7 bar", "safety", 1, 7),
                ComponentRule("CLS_002", "Coolant temperature 20-30°C", "safety", 20, 30),
                ComponentRule("CLS_003", "Coolant level >20% tank capacity", "safety", 0.2, 1.0)
            ]
        )
    
    def get_machine_specification(self) -> Dict:
        """Return complete machine specification in JSON format"""
        spec = {
            "machine_model": "HAAS VF-2",
            "machine_type": "3-Axis Vertical Machining Center",
            "work_envelope": {
                "x_travel": {"min": -406, "max": 406, "units": "mm"},
                "y_travel": {"min": -762, "max": 762, "units": "mm"},
                "z_travel": {"min": 150, "max": 660, "units": "mm"}
            },
            "spindle_specifications": {
                "max_speed": 8100,
                "max_torque": 250,
                "tool_holder": "CAT40",
                "units": "RPM, Nm"
            },
            "components": {}
        }
        
        for comp_id, component in self.components.items():
            spec["components"][comp_id] = {
                "name": component.name,
                "type": component.component_type.value,
                "position": asdict(component.position),
                "rotation": asdict(component.rotation),
                "travel_limits": asdict(component.travel_limits) if component.travel_limits else None,
                "max_velocity": asdict(component.max_velocity) if component.max_velocity else None,
                "visible": component.visible,
                "parent": component.parent_component,
                "children": component.children_components if component.children_components else [],
                "rules": [asdict(rule) for rule in component.rules] if component.rules else []
            }
        
        return spec
    
    def setup_gui(self):
        """Setup the GUI interface"""
        # Main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Machine view
        left_frame = ttk.LabelFrame(main_frame, text="Machine View", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = Canvas(left_frame, bg='lightgray', width=600, height=500)
        self.canvas.pack()
        
        # Right panel - Controls and info
        right_frame = ttk.LabelFrame(main_frame, text="Controls & Status", padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        # Position display
        pos_frame = ttk.LabelFrame(right_frame, text="Current Position")
        pos_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.x_pos_var = tk.StringVar(value="X: 0.000")
        self.y_pos_var = tk.StringVar(value="Y: 0.000")
        self.z_pos_var = tk.StringVar(value="Z: 0.000")
        
        ttk.Label(pos_frame, textvariable=self.x_pos_var).pack()
        ttk.Label(pos_frame, textvariable=self.y_pos_var).pack()
        ttk.Label(pos_frame, textvariable=self.z_pos_var).pack()
        
        # Machine status
        status_frame = ttk.LabelFrame(right_frame, text="Machine Status")
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_var = tk.StringVar(value=f"Status: {self.machine_state}")
        ttk.Label(status_frame, textvariable=self.status_var).pack()
        
        # Component list
        comp_frame = ttk.LabelFrame(right_frame, text="Components")
        comp_frame.pack(fill=tk.BOTH, expand=True)
        
        self.component_tree = ttk.Treeview(comp_frame)
        self.component_tree.pack(fill=tk.BOTH, expand=True)
        
        self.populate_component_tree()
        self.draw_machine()
    
    def populate_component_tree(self):
        """Populate the component tree view"""
        for comp_id, component in self.components.items():
            if component.parent_component is None:  # Root components
                self.component_tree.insert("", "end", comp_id, text=component.name)
                self._add_children_to_tree(comp_id, comp_id)
    
    def _add_children_to_tree(self, parent_id, tree_parent_id):
        """Recursively add children to tree"""
        component = self.components[parent_id]
        if component.children_components:
            for child_id in component.children_components:
                child_comp = self.components[child_id]
                child_tree_id = self.component_tree.insert(
                    tree_parent_id, "end", child_id, text=child_comp.name
                )
                self._add_children_to_tree(child_id, child_tree_id)
    
    def draw_machine(self):
        """Draw simplified 2D representation of machine"""
        self.canvas.delete("all")
        
        # Draw base
        self.canvas.create_rectangle(50, 400, 550, 450, fill="gray", outline="black", width=2)
        
        # Draw column
        self.canvas.create_rectangle(450, 100, 550, 400, fill="lightblue", outline="black", width=2)
        
        # Draw table (Y-axis)
        table_y = 350 + (self.components["table"].position.y / 10)
        self.canvas.create_rectangle(100, table_y, 400, table_y + 30, fill="brown", outline="black", width=2)
        
        # Draw Z-axis carriage
        z_pos = 300 - (self.components["z_axis_carriage"].position.z - 400) / 2
        self.canvas.create_rectangle(460, z_pos, 540, z_pos + 40, fill="green", outline="black", width=2)
        
        # Draw X-axis carriage
        x_pos = 250 + (self.components["x_axis_carriage"].position.x / 2)
        self.canvas.create_rectangle(x_pos, z_pos + 10, x_pos + 60, z_pos + 30, fill="yellow", outline="black", width=2)
        
        # Draw spindle
        self.canvas.create_oval(x_pos + 25, z_pos + 30, x_pos + 35, z_pos + 50, fill="red", outline="black", width=2)
        
        # Update position display
        self.x_pos_var.set(f"X: {self.components['x_axis_carriage'].position.x:.3f}")
        self.y_pos_var.set(f"Y: {self.components['table'].position.y:.3f}")
        self.z_pos_var.set(f"Z: {self.components['z_axis_carriage'].position.z:.3f}")
    
    def run(self):
        """Start the emulator"""
        self.root.mainloop()

if __name__ == "__main__":
    emulator = HaasVF2Emulator()
    
    # Export the machine specification to JSON
    spec = emulator.get_machine_specification()
    with open("haas_vf2_specification.json", "w") as f:
        json.dump(spec, f, indent=2)
    
    print("HAAS VF-2 Emulator initialized")
    print("Machine specification exported to haas_vf2_specification.json")
    print("Starting GUI...")
    
    emulator.run()