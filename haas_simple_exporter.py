#!/usr/bin/env python3
"""
Simplified HAAS VF-2 Blender Model (without problematic boolean operations)
"""

import bpy
import os

class HaasSimpleExporter:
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
        """Create simplified materials"""
        
        # Cast Iron Material
        cast_iron = bpy.data.materials.new(name="CastIron")
        if hasattr(cast_iron, 'use_nodes'):
            cast_iron.use_nodes = True
            nodes = cast_iron.node_tree.nodes
            for node in nodes:
                nodes.remove(node)
            bsdf = cast_iron.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
            output = cast_iron.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
            cast_iron.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
            bsdf.inputs['Base Color'].default_value = (0.15, 0.15, 0.15, 1.0)
        self.materials['cast_iron'] = cast_iron
        
        # Steel Material
        steel = bpy.data.materials.new(name="Steel")
        if hasattr(steel, 'use_nodes'):
            steel.use_nodes = True
            nodes = steel.node_tree.nodes
            for node in nodes:
                nodes.remove(node)
            bsdf = steel.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
            output = steel.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
            steel.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
            bsdf.inputs['Base Color'].default_value = (0.6, 0.6, 0.65, 1.0)
        self.materials['steel'] = steel
        
        # Aluminum Material
        aluminum = bpy.data.materials.new(name="Aluminum")
        if hasattr(aluminum, 'use_nodes'):
            aluminum.use_nodes = True
            nodes = aluminum.node_tree.nodes
            for node in nodes:
                nodes.remove(node)
            bsdf = aluminum.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
            output = aluminum.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
            aluminum.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
            bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)
        self.materials['aluminum'] = aluminum
    
    def create_cube(self, name, size, location, material_name='steel'):
        """Create a cube with material"""
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = (size[0]/2, size[1]/2, size[2]/2)
        bpy.ops.object.transform_apply(scale=True)
        
        if material_name in self.materials:
            obj.data.materials.append(self.materials[material_name])
        
        return obj
    
    def create_cylinder(self, name, radius, height, location, material_name='steel'):
        """Create a cylinder with material"""
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=height, location=location)
        obj = bpy.context.active_object
        obj.name = name
        
        if material_name in self.materials:
            obj.data.materials.append(self.materials[material_name])
        
        return obj
    
    def create_full_machine(self):
        """Create simplified HAAS VF-2 machine"""
        components = {}
        
        print("Creating simplified machine components...")
        
        # Machine Base
        components['base'] = self.create_cube(
            "MachineBase", (1.0, 0.8, 0.1), (0, 0, 0.05), 'cast_iron'
        )
        
        # Column
        components['column'] = self.create_cube(
            "Column", (0.2, 0.15, 0.7), (0, -0.6, 0.45), 'cast_iron'
        )
        components['column'].parent = components['base']
        
        # Worktable (simplified - no T-slots)
        components['table'] = self.create_cube(
            "Worktable", (0.6, 0.4, 0.05), (0, 0, 0.175), 'aluminum'
        )
        components['table'].parent = components['base']
        
        # Z-Axis Carriage
        components['z_carriage'] = self.create_cube(
            "ZAxisCarriage", (0.18, 0.12, 0.1), (0, -0.5, 0.4), 'steel'
        )
        components['z_carriage'].parent = components['column']
        
        # X-Axis Carriage
        components['x_carriage'] = self.create_cube(
            "XAxisCarriage", (0.15, 0.1, 0.08), (0, -0.5, 0.35), 'steel'
        )
        components['x_carriage'].parent = components['z_carriage']
        
        # Spindle Head
        components['spindle_head'] = self.create_cube(
            "SpindleHead", (0.12, 0.08, 0.1), (0, -0.5, 0.3), 'steel'
        )
        components['spindle_head'].parent = components['x_carriage']
        
        # Main Spindle
        components['spindle'] = self.create_cylinder(
            "MainSpindle", 0.025, 0.15, (0, -0.5, 0.25), 'steel'
        )
        components['spindle'].parent = components['spindle_head']
        
        # Workpiece
        components['workpiece'] = self.create_cube(
            "Workpiece", (0.1, 0.08, 0.05), (0, 0, 0.225), 'aluminum'
        )
        components['workpiece'].parent = components['table']
        
        # Set up constraints (simplified)
        self.setup_simple_constraints(components)
        
        return components
    
    def setup_simple_constraints(self, components):
        """Set up basic movement constraints"""
        
        # Y-axis constraint for table
        if 'table' in components:
            table = components['table']
            constraint = table.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_y = True
            constraint.use_max_y = True
            constraint.min_y = -0.762
            constraint.max_y = 0.762
            constraint.use_min_x = True
            constraint.use_max_x = True
            constraint.min_x = 0
            constraint.max_x = 0
            constraint.use_min_z = True
            constraint.use_max_z = True
            constraint.min_z = 0.150
            constraint.max_z = 0.150
        
        # Z-axis constraint
        if 'z_carriage' in components:
            z_carriage = components['z_carriage']
            constraint = z_carriage.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_z = True
            constraint.use_max_z = True
            constraint.min_z = 0.150
            constraint.max_z = 0.660
        
        # X-axis constraint
        if 'x_carriage' in components:
            x_carriage = components['x_carriage']
            constraint = x_carriage.constraints.new(type='LIMIT_LOCATION')
            constraint.use_min_x = True
            constraint.use_max_x = True
            constraint.min_x = -0.406
            constraint.max_x = 0.406
    
    def export_files(self, base_path):
        """Export to various formats"""
        
        # Save Blender file
        blend_file = os.path.join(base_path, "haas_vf2_simple.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_file)
        print(f"Saved: {blend_file}")
        
        # Export FBX
        try:
            fbx_file = os.path.join(base_path, "haas_vf2_simple.fbx")
            bpy.ops.export_scene.fbx(filepath=fbx_file, use_selection=False)
            print(f"Exported: {fbx_file}")
        except:
            print("FBX export failed")

def main():
    """Main execution function"""
    exporter = HaasSimpleExporter()
    
    # Create the machine
    components = exporter.create_full_machine()
    
    # Set up camera and lighting
    bpy.ops.object.camera_add(location=(2, -3, 2))
    bpy.ops.object.light_add(type='SUN', location=(3, 3, 5))
    
    # Export files
    export_path = "/mnt/1tb-ssd/random/fanuc"
    exporter.export_files(export_path)
    
    print("Simplified HAAS VF-2 model complete!")

if __name__ == "__main__":
    main()