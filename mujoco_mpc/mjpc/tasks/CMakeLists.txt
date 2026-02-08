# Copyright 2022 DeepMind Technologies Limited
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Copy the model files to the binary directory to make them available to the
# built binary.

add_custom_target(
  copy_model_resources ALL
  COMMENT "No external model resources required (quadruped only)")

# Copy individual task files so that changes to source files trigger rebuilds.
# Use explicit OUTPUT/DEPENDS per-file instead of a single copy_directory call.
file(GLOB_RECURSE TASK_FILES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "*")

# Reconfigure when task files are added/modified so new/changed .xml are picked up ✅
# This makes CMake re-run configuration when files under ${CMAKE_CURRENT_SOURCE_DIR}
# change (new files are detected), so the per-file copy commands get recreated.
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
  "${CMAKE_CURRENT_SOURCE_DIR}/*"
  "${CMAKE_CURRENT_SOURCE_DIR}/*/*"
  "${CMAKE_CURRENT_SOURCE_DIR}/*/*/*")

set(COPIED_TASK_FILES)
foreach(TASK_FILE ${TASK_FILES})
  # Skip cmake generated files if any accidentally present in source dir
  if(TASK_FILE STREQUAL "CMakeLists.txt")
    continue()
  endif()
  set(SRC "${CMAKE_CURRENT_SOURCE_DIR}/${TASK_FILE}")
  set(DST "${CMAKE_CURRENT_BINARY_DIR}/${TASK_FILE}")
  get_filename_component(DST_DIR ${DST} DIRECTORY)
  add_custom_command(
    OUTPUT "${DST}"
    COMMAND ${CMAKE_COMMAND} -E make_directory "${DST_DIR}"
    COMMAND ${CMAKE_COMMAND} -E copy "${SRC}" "${DST}"
    DEPENDS "${SRC}"
    VERBATIM
    )
  list(APPEND COPIED_TASK_FILES "${DST}")
endforeach()

add_custom_target(copy_resources ALL DEPENDS ${COPIED_TASK_FILES}
        COMMENT "Copying tasks into binary directory")

# Ensure menagerie/dm_control model assets are copied first, then our local
# `mjpc/tasks` files overwrite them. This prevents external assets (e.g. from
# menagerie unitree_a1) from clobbering manually fixed meshes like `thigh.obj`.
add_dependencies(copy_resources copy_model_resources)

add_dependencies(libmjpc copy_model_resources)
