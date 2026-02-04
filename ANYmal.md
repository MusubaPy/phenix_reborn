# ANYmal C Integration Guide for MuJoCo MPC

## Prerequisites

### 1. Get ANYmal C Model
```bash
cd /tmp
git clone https://github.com/leggedrobotics/anymal_c_simple_description.git

# Or use anymal_c_velocity (more complete):
pip install anymal-c-velocity
python3 -c "import anymal_c_velocity; print(anymal_c_velocity.__path__)"
# Model at: /tmp/anymal_c_velocity/src/anymal_c_velocity/anymal_c/xmls/anymal_c.xml
```

### 2. Repository Structure
```
/phenix_ws/mujoco_mpc/
├── mjpc/tasks/
│   ├── quadruped_vanila/   # Vanilla MPC task
│   │   ├── anymal.xml      # Robot model (to create)
│   │   ├── task_flat_vanila.xml
│   │   ├── quadruped_vanila.h
│   │   └── quadruped_vanila.cc
│   └── quadruped_mod/      # Modified MPC (Alexander/Kuznetsov)
│       ├── anymal.xml
│       ├── task_flat_mod.xml
│       ├── quadruped_mod.h
│       └── quadruped_mod.cc
└── build/
    └── mjpc/tasks/  # CMake copies files here
```

## Step-by-Step Implementation

### STEP 1: Prepare ANYmal Model

#### 1.1 Copy Assets
```bash
# Copy meshes and textures
cp -r /tmp/anymal_c_velocity/src/anymal_c_velocity/anymal_c/meshes \
      /phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_vanila/assets_anymal/

# Copy original XML as base
cp /tmp/anymal_c_velocity/src/anymal_c_velocity/anymal_c/xmls/anymal_c.xml \
   /phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_vanila/anymal.xml
```

#### 1.2 Modify anymal.xml (MINIMAL CHANGES!)

**Change 1: meshdir**
```xml
<!-- OLD -->
<compiler angle="radian" meshdir="assets" texturedir="assets" autolimits="true"/>

<!-- NEW -->
<compiler angle="radian" meshdir="assets_anymal" texturedir="assets_anymal" autolimits="true"/>
```

**Change 2: Add MPC sites**
```xml
<!-- After <site name="imu" ...> add: -->
<site name="torso" pos="0 0 0" group="5"/>
<site name="head" pos="0.3 0 0.05" group="5"/>
```

**Change 3: Remove <sensor> section**
```xml
<!-- DELETE THIS ENTIRE SECTION (conflicts with MPC user sensors): -->
<sensor>
  <gyro name="imu_ang_vel" site="imu"/>
  <velocimeter name="imu_lin_vel" site="imu"/>
  <accelerometer name="imu_lin_acc" site="imu"/>
  <subtreeangmom name="root_angmom" body="base"/>
</sensor>
```

**DO NOT change:**
- Body names (LF_HIP, RF_HIP, LH_HIP, RH_HIP - uppercase!)
- Joint names (LF_HAA, LF_HFE, LF_KFE, etc.)
- Foot geom names (LF_foot, RF_foot, LH_foot, RH_foot)
- Site names (LF, RF, LH, RH)
- Any quaternions, positions, inertias

#### 1.3 Copy to mod
```bash
cp /phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_vanila/anymal.xml \
   /phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_mod/
```

---

### STEP 2: Update Task XML Files

#### 2.1 Update task_flat_vanila.xml

**Change actuators** (from A1 joints to ANYmal joints):
```xml
<actuator>
  <general class="torque" name="LF_hip" joint="LF_HAA"/>
  <general class="torque" name="LF_thigh" joint="LF_HFE"/>
  <general class="torque" name="LF_calf" joint="LF_KFE"/>
  <general class="torque" name="RF_hip" joint="RF_HAA"/>
  <general class="torque" name="RF_thigh" joint="RF_HFE"/>
  <general class="torque" name="RF_calf" joint="RF_KFE"/>
  <general class="torque" name="LH_hip" joint="LH_HAA"/>
  <general class="torque" name="LH_thigh" joint="LH_HFE"/>
  <general class="torque" name="LH_calf" joint="LH_KFE"/>
  <general class="torque" name="RH_hip" joint="RH_HAA"/>
  <general class="torque" name="RH_thigh" joint="RH_HFE"/>
  <general class="torque" name="RH_calf" joint="RH_KFE"/>
</actuator>
```

**Update jointpos sensors:**
```xml
<jointpos name="pos_LF_hip_joint" joint="LF_HAA" />
<jointpos name="pos_LF_thigh_joint" joint="LF_HFE" />
<jointpos name="pos_LF_calf_joint" joint="LF_KFE" />
<!-- ... repeat for RF, LH, RH -->
```

**Update keyframes** (ANYmal is taller than A1):
```xml
<keyframe>
  <key name="home"
       qpos="0 0 0.54
             1 0 0 0
             0.0 0.4 -0.8
             0.0 0.4 -0.8
             0.0 -0.4 0.8
             0.0 -0.4 0.8"/>
  <key name="crouch"
       qpos="0 0 0.38
             1 0 0 0
             0 0.6 -1.2
             0 0.6 -1.2
             0 -0.6 1.2
             0 -0.6 1.2"/>
</keyframe>
```

**Update actuator gains** (ANYmal has 80Nm, A1 has 33.5Nm):
```xml
<default class="torque">
  <general gainprm="80" ctrllimited="true" ctrlrange="-1 1"/>
</default>
```

**Remove residual sensors** (code will compute them directly):
```xml
<!-- DELETE these lines: -->
<subtreecom    name="torso_subtreecom" body="base"/>
<subtreelinvel name="torso_subtreelinvel" body="base"/>
<subtreelinvel name="torso_angmom" body="base"/>
```

#### 2.2 Update task_flat_mod.xml
Same changes as above, plus remove:
```xml
<accelerometer name="torso_subtreelinacc" site="torso"/>
<subtreeangmom name="torso_angmom" body="base"/>
```

---

### STEP 3: Update C++ Code

#### 3.1 Update quadruped_vanila.cc

**Find and replace geom names:**
```cpp
// OLD:
for (const char* footname : {"LF", "RF", "LH", "RH"}) {

// NEW:
for (const char* footname : {"LF_foot", "RF_foot", "LH_foot", "RH_foot"}) {
```

**Find and replace body names:**
```cpp
// OLD:
for (const char* shouldername : {"LF_hip", "RF_hip", "LH_hip", "RH_hip"}) {

// NEW (uppercase!):
for (const char* shouldername : {"LF_HIP", "RF_HIP", "LH_HIP", "RH_HIP"}) {
```

**Replace SensorByName calls with direct API:**

Pattern 1 - subtree COM:
```cpp
// OLD:
double* compos = SensorByName(model, data, "torso_subtreecom");

// NEW:
double compos[3];
mju_copy3(compos, data->subtree_com + 3*torso_body_id_);
```

Pattern 2 - subtree linear velocity:
```cpp
// OLD:
double* comvel = SensorByName(model, data, "torso_subtreelinvel");

// NEW:
double comvel[3];
mju_copy3(comvel, data->subtree_linvel + 3*torso_body_id_);
```

Pattern 3 - angular momentum:
```cpp
// OLD:
mju_copy3(residual + counter, SensorByName(model, data, "torso_angmom"));

// NEW:
double angmom[3];
mju_copy3(angmom, data->subtree_angmom + 3*torso_body_id_);
mju_copy3(residual + counter, angmom);
```

**Important:** Inside `ResidualFn` methods use `torso_body_id_`, outside use `residual_.torso_body_id_`

#### 3.2 Update quadruped_mod.cc
Same changes as quadruped_vanila.cc

#### 3.3 Update constants

**quadruped_vanila.h:**
```cpp
// Height and foot radius
static constexpr double kHeightQuadruped = 0.35;  // ANYmal standing height
static constexpr double kFootRadius = 0.03;       // ANYmal foot radius
```

---

### STEP 4: Build and Test

```bash
cd /phenix_ws/mujoco_mpc/build
cmake --build . --config=Release

# Test loading
python3 << 'PYEOF'
import mujoco
model = mujoco.MjModel.from_xml_path("/phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_vanila/task_flat_vanila.xml")
print(f"✅ Model loaded: {model.nbody} bodies, {model.nu} actuators")
PYEOF

# Test run
/phenix_ws/mujoco_mpc/build/bin/mjpc_vanila --task "Quadruped Flat"
```

---

## Common Issues and Solutions

### Issue 1: "User sensors must be specified first"
**Symptom:** `ERROR: Cost construction from XML: User sensors specifying residuals must be specified first and sequentially`

**Debug:**
```cpp
// Add to task.cc around line 207:
printf("[DEBUG] First sensor type = %d (mjSENS_USER=%d)\n", 
       model->sensor_type[0], mjSENS_USER);
printf("[DEBUG] First sensor name = '%s'\n", 
       model->names + model->name_sensoradr[0]);
```

**Solution:** Remove `<sensor>` section from anymal.xml (IMU sensors come before USER sensors)

### Issue 2: "sensor 'torso_subtreecom' not found"
**Solution:** Replace all `SensorByName()` calls with direct MuJoCo API (see Step 3.1)

### Issue 3: "geom 'LF' not found"
**Solution:** Update to use `LF_foot` instead of `LF` (ANYmal naming convention)

### Issue 4: Robot falls immediately
**Symptoms:** Feet under floor (z < 0), robot collapses

**Check keyframe:**
```python
import mujoco, numpy as np
model = mujoco.MjModel.from_xml_path("task_flat_vanila.xml")
data = mujoco.MjData(model)
mujoco.mj_resetDataKeyframe(model, data, 0)
mujoco.mj_forward(model, data)

for site_name in ['LF', 'RF', 'LH', 'RH']:
    site_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, site_name)
    print(f"{site_name}: z={data.site_xpos[site_id][2]:.4f}")
# Should be positive (above ground)!
```

**Solution:** Use z=0.54 for ANYmal base height (not 0.4)

### Issue 5: Legs twisted/inverted
**Solution:** Check that quaternions and joint axes from original XML are preserved

### Issue 6: MPC generates zero controls
**Debug:**
```cpp
// In app.cc ControlCallback:
printf("[DEBUG] ctrl[0]=%.4f, action_enabled=%d\n", 
       data->ctrl[0], sim->agent->action_enabled);
```

**Common causes:**
- Plan thread not running
- Horizon/timestep misconfigured  
- Cost function returning NaN/inf

---

## Key Differences: A1 vs ANYmal C

| Aspect | Unitree A1 | ANYmal C |
|--------|-----------|----------|
| **Body names** | lowercase (LF_hip) | UPPERCASE (LF_HIP) |
| **Joint names** | *_hip_joint, *_thigh_joint, *_calf_joint | *_HAA, *_HFE, *_KFE |
| **Foot geoms** | LF, RF, LH, RH | LF_foot, RF_foot, LH_foot, RH_foot |
| **Foot order** | FL, FR, RL, RR | LF, RF, LH, RH |
| **Base height** | 0.62m (in XML) | 0.62m (in XML) |
| **Standing height** | ~0.4m keyframe | ~0.54m keyframe |
| **Mass** | 12 kg | 19.2 kg |
| **Max torque** | 33.5 Nm | 80 Nm |
| **Foot radius** | 0.02 m | 0.03 m |

---

## Build System Notes

**CMake copies XML files to build directory:**
```cmake
# mjpc/tasks/quadruped_vanila/CMakeLists.txt
file(GLOB TASK_FILES *.xml)
foreach(FILE ${TASK_FILES})
  configure_file(${FILE} ${CMAKE_CURRENT_BINARY_DIR}/ COPYONLY)
endforeach()
```

**After XML changes:**
```bash
# Option 1: Manual copy
cp mjpc/tasks/quadruped_vanila/*.xml build/mjpc/tasks/quadruped_vanila/

# Option 2: Rebuild (CMake will copy)
cd build && cmake --build . --target mjpc_vanila
```

---

## Testing Checklist

- [ ] Model loads without errors
- [ ] All 12 actuators found (LF/RF/LH/RH × HAA/HFE/KFE)
- [ ] All 4 foot geoms found (LF_foot, RF_foot, LH_foot, RH_foot)
- [ ] All 4 shoulder bodies found (LF_HIP, RF_HIP, LH_HIP, RH_HIP)
- [ ] Foot sites at positive z in home keyframe
- [ ] First sensor is USER type (mjSENS_USER=42)
- [ ] No "sensor not found" errors
- [ ] MPC plan thread runs continuously
- [ ] Controls are non-zero after planning starts
- [ ] Robot maintains balance for >5 seconds

---

## Final File Locations

```
/phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_vanila/
├── anymal.xml                  # Modified original (3 changes only)
├── assets_anymal/              # Meshes and textures
│   ├── *.obj
│   └── *.png
├── task_flat_vanila.xml       # Updated actuators, sensors, keyframes
├── quadruped_vanila.h         # Updated constants
└── quadruped_vanila.cc        # Updated names and sensor API

/phenix_ws/mujoco_mpc/mjpc/tasks/quadruped_mod/
└── (same structure)

/phenix_ws/mujoco_mpc/build/mjpc/tasks/
└── (CMake copies here - check after changes!)
```

---

## Quick Reset to Original

```bash
cd /phenix_ws/mujoco_mpc
git status  # Check what's modified
git diff    # Review changes

# Reset specific files:
git checkout mjpc/tasks/quadruped_vanila/
git checkout mjpc/tasks/quadruped_mod/

# Or reset everything:
git reset --hard HEAD
git clean -fd

# Rebuild:
cd build && cmake --build . --config=Release
```

---

## Success Criteria

When properly implemented:
1. **Model loads:** No XML parsing errors
2. **Spawns upright:** Feet slightly above ground (z ≈ 0.02m)
3. **Plans continuously:** PlanIteration called repeatedly
4. **Generates controls:** ctrl[] values non-zero and varying
5. **Maintains balance:** Robot stands for several seconds
6. **Responds to commands:** Changes gait when UI buttons pressed
