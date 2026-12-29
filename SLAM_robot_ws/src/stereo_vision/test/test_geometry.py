import numpy as np
from stereo_vision.depth_to_cloud import obstacle_bounds
from stereo_vision.stereo_listener import stereo_depth


def test_stereo_contact():
    # A 1 m surface with focal length 400 px and camera height 0.17 m.
    image = np.full((480, 640, 3), 200, np.uint8)
    image[108:308] = (60, 120, 210)
    depth = stereo_depth(image, image, 400, 400, 240, 0.12, 0.17)
    assert abs(depth[240, 320] - 1) < 0.02
    assert np.isnan(depth[50, 320]) and np.isnan(depth[240, 0])
    assert abs(depth[440, 320] - 0.34) < 0.001
    blank = np.full_like(image, 200)
    assert np.isnan(stereo_depth(image, blank, 400, 400, 240, 0.12, 0.17)).all()


def test_tile_joint_does_not_block_doorway():
    image = np.full((480, 640, 3), 210, np.uint8)
    image[416:418] = 30
    image[418:] = 216
    depth = stereo_depth(image, image, 400, 400, 240, 0.12, 0.17)
    assert np.isnan(depth[:240]).all()


def test_separate_surfaces_and_reject_outlier():
    x, y, z = np.mgrid[0:0.61:0.05, 0:0.51:0.05, 0.05:0.61:0.05]
    points = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
    boxes = list(obstacle_bounds(np.vstack([points, points + [1, 0, 0], [0, 0, 2]])))
    assert len(boxes) == 2
    for i, (centre, size) in enumerate(boxes):
        np.testing.assert_allclose(centre, [0.3 + i, 0.25, 0.3], atol=0.01)
        np.testing.assert_allclose(size, [0.6, 0.5, 0.6], atol=0.01)
