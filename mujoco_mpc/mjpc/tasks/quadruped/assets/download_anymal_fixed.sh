#!/bin/bash
BASE_URL="https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/anybotics_anymal_c/assets"

# Download mesh files
meshes=(
  "base_0.obj" "base_1.obj" "base_2.obj" "base_3.obj" "base_4.obj" "base_5.obj"
  "top_shell.obj" "bottom_shell.obj" "remote.obj" "handle.obj" "face.obj"
  "wide_angle_camera.obj" "depth_camera.obj" "battery.obj" "lidar_cage.obj"
  "lidar.obj" "drive.obj" "hip_l.obj" "thigh.obj" "shank_l.obj" "foot.obj"
  "hip_r.obj" "hatch.obj" "shank_r.obj"
)

# Download texture files
textures=(
  "base.png" "top_shell.png" "bottom_shell.png" "remote.png" "hatch.png"
  "handle.png" "face.png" "battery.png" "lidar_cage.png" "depth_camera.png"
  "wide_angle_camera.png" "lidar.png" "drive.png" "hip_l.png" "shank_l.png"
  "foot.png" "thigh.png" "shank_r.png" "hip_r.png"
)

echo "Downloading mesh files..."
for file in "${meshes[@]}"; do
  echo "  $file"
  curl -s -L -o "$file" "$BASE_URL/$file"
  if [ $(stat -c%s "$file") -lt 100 ]; then
    echo "    WARNING: File too small, may have failed"
  fi
done

echo "Downloading texture files..."
for file in "${textures[@]}"; do
  echo "  $file"
  curl -s -L -o "$file" "$BASE_URL/$file"
  if [ $(stat -c%s "$file") -lt 100 ]; then
    echo "    WARNING: File too small, may have failed"
  fi
done

echo "Done!"
