#!/usr/bin/env python3
"""
HAAS VF-2 Blender 3D Model Generator
Creates accurate 3D geometry with materials, constraints and proper hierarchy
"""

import bpy
import bmesh
from mathutils import Vector, Matrix
import json
import os

class HaasBlenderExporter:
    def __init__(self):
        self.clear_scene()
        self.materials = {}
        self.create_materials()
        
    def clear_scene(self):
        """Clear default scene"""
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        
        # Clear materials
        for material in bpy.data.materials:
            bpy.data.materials.remove(material)
    
    def create_materials(self):
        """Create realistic materials for machine components"""
        
        # Cast Iron Material (Base, Column)
        cast_iron = bpy.data.materials.new(name="CastIron")
        cast_iron.use_nodes = True
        
        # Clear existing nodes
        nodes = cast_iron.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        # Add principled BSDF
        bsdf = cast_iron.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = cast_iron.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        cast_iron.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.15, 0.15, 0.15, 1.0)  # Dark gray
        bsdf.inputs['Metallic'].default_value = 0.8
        bsdf.inputs['Roughness'].default_value = 0.4
        
        self.materials['cast_iron'] = cast_iron
        
        # Steel Material (Moving parts)
        steel = bpy.data.materials.new(name="Steel")
        steel.use_nodes = True
        
        # Clear existing nodes
        nodes = steel.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        bsdf = steel.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = steel.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        steel.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.6, 0.6, 0.65, 1.0)  # Steel gray
        bsdf.inputs['Metallic'].default_value = 0.9
        bsdf.inputs['Roughness'].default_value = 0.2
        
        self.materials['steel'] = steel
        
        # Aluminum Material (Worktable)
        aluminum = bpy.data.materials.new(name="Aluminum")
        aluminum.use_nodes = True
        
        # Clear existing nodes
        nodes = aluminum.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        bsdf = aluminum.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = aluminum.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        aluminum.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)  # Light gray
        bsdf.inputs['Metallic'].default_value = 0.9
        bsdf.inputs['Roughness'].default_value = 0.1
        
        self.materials['aluminum'] = aluminum
        
        # Spindle Material (High precision)
        spindle = bpy.data.materials.new(name="Spindle")
        spindle.use_nodes = True
        
        # Clear existing nodes
        nodes = spindle.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        bsdf = spindle.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = spindle.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        spindle.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1.0)  # Very light
        bsdf.inputs['Metallic'].default_value = 0.95
        bsdf.inputs['Roughness'].default_value = 0.05
        
        self.materials['spindle'] = spindle
        
        # Tool Material (Carbide)
        tool = bpy.data.materials.new(name="CarbideTool")
        tool.use_nodes = True
        
        # Clear existing nodes
        nodes = tool.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        bsdf = tool.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = tool.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        tool.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.3, 0.3, 0.35, 1.0)  # Dark metallic
        bsdf.inputs['Metallic'].default_value = 0.8
        bsdf.inputs['Roughness'].default_value = 0.3
        
        self.materials['tool'] = tool
        
        # Safety Glass Material
        glass = bpy.data.materials.new(name="SafetyGlass")
        glass.use_nodes = True
        
        # Clear existing nodes
        nodes = glass.node_tree.nodes
        for node in nodes:
            nodes.remove(node)
        
        bsdf = glass.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
        output = glass.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
        glass.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        bsdf.inputs['Base Color'].default_value = (0.8, 0.9, 1.0, 1.0)  # Light blue tint
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.0
        if 'Transmission' in bsdf.inputs:
            bsdf.inputs['Transmission'].default_value = 0.9
        if 'Alpha' in bsdf.inputs:
            bsdf.inputs['Alpha'].default_value = 0.3
        
        glass.blend_method = 'BLEND'
        self.materials['glass'] = glass
    
    def create_cube_geometry(self, name, size, location, material_name='steel'):
        """Create a cube with specified dimensions"""
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.active_object
        obj.name = name
        
        # Scale to size
        obj.scale = (size[0]/2, size[1]/2, size[2]/2)
        bpy.ops.object.transform_apply(scale=True)
        
        # Apply material
        if material_name in self.materials:
            obj.data.materials.append(self.materials[material_name])
        
        return obj
    
    def create_cylinder_geometry(self, name, radius, height, location, material_name='steel'):
        """Create a cylinder with specified dimensions"""
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=height, location=location)
        obj = bpy.context.active_object
        obj.name = name
        
        # Apply material
        if material_name in self.materials:
            obj.data.materials.append(self.materials[material_name])
        
        return obj
    
    def create_machine_base(self):
        """Create machine base geometry"""
        base = self.create_cube_geometry(
            "MachineBase", 
            (1.0, 0.8, 0.1),  # Convert mm to meters
            (0, 0, 0.05),
            'cast_iron'
        )
        return base
    
    def create_column(self):
        """Create column geometry"""
        column = self.create_cube_geometry(
            "Column",
            (0.2, 0.15, 0.7),  # Convert mm to meters
            (0, -0.6, 0.45),
            'cast_iron'
        )
        return column
    
    def create_worktable(self):
        """Create worktable with T-slots"""
        table = self.create_cube_geometry(
            "Worktable",
            (0.6, 0.4, 0.05),  # Convert mm to meters
            (0, 0, 0.175),
            'aluminum'
        )
        
        # Add T-slots using boolean operations
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        
        # Create T-slot grooves
        for i in range(-2, 3):
            slot_y = i * 0.08  # Convert mm to meters
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, slot_y, 0.18))
            slot = bpy.context.active_object
            slot.scale = (0.5, 0.008, 0.015)
            slot.name = f"TSlot_{i}"
            
            # Boolean modifier to cut slots
            bool_mod = table.modifiers.new(name=f"TSlot_Bool_{i}", type='BOOLEAN')
            bool_mod.operation = 'DIFFERENCE'
            bool_mod.object = slot
            
            # Hide the slot cutter
            slot.hide_set(True)
        
        return table
    
    def create_z_axis_carriage(self):
        """Create Z-axis carriage"""
        carriage = self.create_cube_geometry(
            "ZAxisCarriage",
            (0.18, 0.12, 0.1),  # Convert mm to meters
            (0, -0.5, 0.4),
            'steel'
        )
        return carriage
    
    def create_x_axis_carriage(self):
        """Create X-axis carriage"""
        carriage = self.create_cube_geometry(
            "XAxisCarriage",
            (0.15, 0.1, 0.08),  # Convert mm to meters
            (0, -0.5, 0.35),
            'steel'
        )
        return carriage
    
    def create_spindle_head(self):
        """Create spindle head"""
        head = self.create_cube_geometry(
            "SpindleHead",
            (0.12, 0.08, 0.1),  # Convert mm to meters
            (0, -0.5, 0.3),
            'steel'
        )
        return head
    
    def create_spindle(self):
        """Create main spindle"""
        spindle = self.create_cylinder_geometry(
            "MainSpindle",
            0.025,  # 50mm diameter -> 0.05m
            0.15,   # 150mm length -> 0.15m
            (0, -0.5, 0.25),
            'spindle'
        )
        return spindle
    
    def create_tool_holder(self):
        """Create CAT40 tool holder"""
        # Main taper body
        bpy.ops.mesh.primitive_cone_add(radius1=0.02, radius2=0.015, depth=0.06, location=(0, -0.5, 0.2))
        holder = bpy.context.active_object
        holder.name = "CAT40_ToolHolder"
        
        if 'spindle' in self.materials:
            holder.data.materials.append(self.materials['spindle'])
        
        return holder
    
    def create_cutting_tool(self):
        """Create end mill cutting tool"""
        # Tool shank
        shank = self.create_cylinder_geometry(
            "ToolShank",
            0.006,  # 12mm diameter -> 0.012m
            0.08,   # 80mm length -> 0.08m
            (0, -0.5, 0.14),
            'tool'
        )
        
        # Cutting portion
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.03, location=(0, -0.5, 0.1))
        cutting_end = bpy.context.active_object
        cutting_end.name = "CuttingEnd"
        
        if 'tool' in self.materials:
            cutting_end.data.materials.append(self.materials['tool'])
        
        # Parent cutting end to shank
        cutting_end.parent = shank
        
        return shank
    
    def create_workpiece(self):
        """Create sample workpiece"""
        workpiece = self.create_cube_geometry(
            "Workpiece",
            (0.1, 0.08, 0.05),  # Convert mm to meters
            (0, 0, 0.225),
            'aluminum'
        )
        return workpiece
    
    def create_vise(self):
        """Create machine vise"""
        # Vise base
        base = self.create_cube_geometry(
            "ViseBase",
            (0.2, 0.12, 0.04),  # Convert mm to meters
            (0, 0, 0.195),
            'steel'
        )
        
        # Fixed jaw
        fixed_jaw = self.create_cube_geometry(
            "ViseFixedJaw",
            (0.02, 0.12, 0.06),
            (-0.06, 0, 0.235),
            'steel'
        )
        fixed_jaw.parent = base
        
        # Movable jaw
        movable_jaw = self.create_cube_geometry(
            "ViseMovableJaw",
            (0.02, 0.12, 0.06),
            (0.02, 0, 0.235),
            'steel'
        )
        movable_jaw.parent = base
        
        return base
    
    def create_safety_door(self):
        """Create safety door"""
        # Door frame
        frame = self.create_cube_geometry(
            "DoorFrame",
            (0.02, 0.6, 0.8),  # Convert mm to meters
            (0.5, 0, 0.4),
            'steel'
        )
        
        # Door panel with glass
        panel = self.create_cube_geometry(
            "DoorPanel",
            (0.015, 0.55, 0.75),
            (0.48, 0, 0.4),
            'glass'
        )
        panel.parent = frame
        
        return frame
    
    def create_coolant_system(self):
        """Create coolant tank and lines"""
        tank = self.create_cube_geometry(
            "CoolantTank",
            (0.15, 0.1, 0.08),  # Convert mm to meters
            (-0.4, -0.2, 0.14),
            'steel'
        )
        return tank
    
    def setup_constraints(self, components):
        """Set up movement constraints for axes"""
        
        # Y-axis constraint for table
        if 'table' in components:
            table = components['table']
            constraint = table.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_y = True
            constraint.use_max_y = True
            constraint.min_y = -0.762  # Convert mm to meters
            constraint.max_y = 0.762
            constraint.use_min_x = True
            constraint.use_max_x = True
            constraint.min_x = 0
            constraint.max_x = 0
            constraint.use_min_z = True
            constraint.use_max_z = True
            constraint.min_z = 0.150
            constraint.max_z = 0.150
        
        # Z-axis constraint for carriage
        if 'z_carriage' in components:
            z_carriage = components['z_carriage']
            constraint = z_carriage.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_z = True
            constraint.use_max_z = True
            constraint.min_z = 0.150
            constraint.max_z = 0.660
            constraint.use_min_x = True
            constraint.use_max_x = True
            constraint.min_x = 0
            constraint.max_x = 0
            constraint.use_min_y = True
            constraint.use_max_y = True
            constraint.min_y = -0.500
            constraint.max_y = -0.500
        
        # X-axis constraint for carriage
        if 'x_carriage' in components:
            x_carriage = components['x_carriage']
            constraint = x_carriage.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_x = True
            constraint.use_max_x = True
            constraint.min_x = -0.406
            constraint.max_x = 0.406
            constraint.use_min_y = True
            constraint.use_max_y = True
            constraint.min_y = -0.500
            constraint.max_y = -0.500
            constraint.use_min_z = True
            constraint.use_max_z = True
            constraint.min_z = 0.400
            constraint.max_z = 0.400
    
    def setup_hierarchy(self, components):
        """Set up parent-child relationships"""
        if 'column' in components and 'base' in components:
            components['column'].parent = components['base']
            
        if 'table' in components and 'base' in components:
            components['table'].parent = components['base']
            
        if 'z_carriage' in components and 'column' in components:
            components['z_carriage'].parent = components['column']
            
        if 'x_carriage' in components and 'z_carriage' in components:
            components['x_carriage'].parent = components['z_carriage']
            
        if 'spindle_head' in components and 'x_carriage' in components:
            components['spindle_head'].parent = components['x_carriage']
            
        if 'spindle' in components and 'spindle_head' in components:
            components['spindle'].parent = components['spindle_head']
            
        if 'tool_holder' in components and 'spindle' in components:
            components['tool_holder'].parent = components['spindle']
            
        if 'cutting_tool' in components and 'tool_holder' in components:
            components['cutting_tool'].parent = components['tool_holder']
            
        if 'workpiece' in components and 'table' in components:
            components['workpiece'].parent = components['table']
            
        if 'vise' in components and 'table' in components:
            components['vise'].parent = components['table']
            
        if 'safety_door' in components and 'base' in components:
            components['safety_door'].parent = components['base']
            
        if 'coolant' in components and 'base' in components:
            components['coolant'].parent = components['base']
    
    def create_full_machine(self):
        """Create complete HAAS VF-2 machine"""
        components = {}
        
        print("Creating machine components...")
        
        components['base'] = self.create_machine_base()
        components['column'] = self.create_column()
        components['table'] = self.create_worktable()
        components['z_carriage'] = self.create_z_axis_carriage()
        components['x_carriage'] = self.create_x_axis_carriage()
        components['spindle_head'] = self.create_spindle_head()
        components['spindle'] = self.create_spindle()
        components['tool_holder'] = self.create_tool_holder()
        components['cutting_tool'] = self.create_cutting_tool()
        components['workpiece'] = self.create_workpiece()
        components['vise'] = self.create_vise()
        components['safety_door'] = self.create_safety_door()
        components['coolant'] = self.create_coolant_system()
        
        print("Setting up hierarchy...")
        self.setup_hierarchy(components)
        
        print("Setting up constraints...")
        self.setup_constraints(components)
        
        return components
    
    def export_files(self, base_path):
        """Export to various formats"""
        
        # Save Blender file
        blend_file = os.path.join(base_path, "haas_vf2_machine.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_file)
        print(f"Saved: {blend_file}")
        
        # Export FBX
        fbx_file = os.path.join(base_path, "haas_vf2_machine.fbx")
        bpy.ops.export_scene.fbx(filepath=fbx_file, use_selection=False, 
                                embed_textures=True, path_mode='COPY')
        print(f"Exported: {fbx_file}")
        
        # Export OBJ (if available)
        try:
            obj_file = os.path.join(base_path, "haas_vf2_machine.obj")
            bpy.ops.wm.obj_export(filepath=obj_file, export_selected_objects=False)
            print(f"Exported: {obj_file}")
        except:
            print("OBJ export not available in this Blender version")

def main():
    """Main execution function"""
    exporter = HaasBlenderExporter()
    
    # Create the machine
    components = exporter.create_full_machine()
    
    # Set up camera and lighting
    bpy.ops.object.camera_add(location=(2, -3, 2))
    bpy.ops.object.light_add(type='SUN', location=(3, 3, 5))
    
    # Export files
    export_path = "/mnt/1tb-ssd/random/fanuc"
    exporter.export_files(export_path)
    
    print("HAAS VF-2 3D model creation complete!")
    print(f"Files exported to: {export_path}")

if __name__ == "__main__":
    main()