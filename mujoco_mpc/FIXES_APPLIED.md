# Fixes Applied to ANYmal Integration

## Issue 1: Repeated Default Class Names
**Error**: `XML Error: repeated default class name`
**Cause**: Both `a1_modified.xml` and `anymal_c_modified.xml` defined the same default class names (`visual`, `collision`, `foot`)
**Fix**: Renamed ANYmal classes to be unique:
- `class="visual"` → `class="anymal_visual"`
- `class="collision"` → `class="anymal_collision"`  
- `class="foot"` → `class="anymal_foot"`

## Issue 2: Fractal Terrain Path Resolution
**Error**: `Error opening file 'mjpc/tasks/quadruped/assets/mjpc/tasks/quadruped/assets/fractal_noise.png'`
**Cause**: Path was being doubled due to compiler meshdir setting
**Fix**: Changed `fractal.xml` to use simple filenames without path prefixes:
- `file="../assets/fractal_noise.png"` → `file="fractal_noise.png"`

## Issue 3: Missing Foot Geoms
**Error**: `ERROR: geom 'HL' not found`
**Cause**: Code expects A1 naming convention (FL, HL, FR, HR) but ANYmal used (FL, RL, FR, RR)
**Fix**: Renamed rear leg geoms and sites:
- `geom name="RL"` → `geom name="HL"`
- `geom name="RR"` → `geom name="HR"`
- `site name="RL"` → `site name="HL"`
- `site name="RR"` → `site name="HR"`

## Issue 4: Missing Body Names
**Error**: `ERROR: body 'HL_hip' not found`
**Cause**: Body names also needed to match A1 convention
**Fix**: Renamed all rear leg bodies, joints, and references:
- Bodies: `RL_hip/thigh/calf` → `HL_hip/thigh/calf`, `RR_*` → `HR_*`
- Joints: `RL_hip_joint` → `HL_hip_joint`, etc.
- Actuators: Updated in task_flat.xml and task_hill.xml
- Sensors: Updated framepos and jointpos references
- Contacts: Updated exclude body references

## Files Modified
1. `anymal_c_modified.xml` - Class names, body names, joint names, geom names
2. `assets/fractal.xml` - File paths
3. `task_flat.xml` - Sensor names, actuator joints
4. `task_hill.xml` - Sensor names, actuator joints

## Verification
✅ Both task XML files load without errors
✅ Simulation runs stable for 10+ steps  
✅ mjpc application launches successfully
✅ No XML parsing errors
✅ No segmentation faults

## Final Status
**RESOLVED**: All issues fixed, ANYmal C robot fully functional in mujoco_mpc.
