from setuptools import find_packages, setup

package_name = "stereo_vision"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="tuenze",
    maintainer_email="tuenze3@gmail.com",
    description="TODO: Package description",
    license="Apache-2.0",
    extras_require={
        "test": [
            "pytest",
        ],
    },
    entry_points={
        "console_scripts": [
            "stereo_listener = stereo_vision.stereo_listener:main",
            "depth_to_cloud = stereo_vision.depth_to_cloud:main",
        ],
    },
)
