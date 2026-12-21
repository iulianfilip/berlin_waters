Cloudini V6 test fixture generated with the official Cloudini 1.5.1 converter.

The compressed and decoded ROS 2 CDR messages describe a 2 x 64 point cloud
with x, y, z, intensity, ring, and offset_time fields, including padding.
The decoded message was produced by the native upstream converter and is the
reference for the Python/WebAssembly streaming decoder.
Unused padding bytes in the decoded reference are set to zero; comparisons
check the declared fields, dimensions, and ROS header.
