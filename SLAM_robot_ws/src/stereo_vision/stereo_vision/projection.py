import numpy as np


def depth_to_xyz(depth, fx, fy, cx, cy, stride=1):

    # Downsample depth image
    sampled = depth[::stride, ::stride]

    # Find valid pixels
    rows, cols = np.nonzero(np.isfinite(sampled) & (sampled > 0))

    # Extract depth and original pixel coordinates
    z = sampled[rows, cols]

    u = (cols * stride).astype(np.float32)
    v = (rows * stride).astype(np.float32)

    # Camera back-projection
    x = (u - cx) * z / fx
    y = (v - cy) * z / fy

    # Combine XYZ coordinates
    points = np.column_stack((x, y, z))

    return points.astype(np.float32)
