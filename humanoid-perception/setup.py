import os
from glob import glob

from setuptools import find_packages, setup

package_name = "humanoid_perception"


def tree(folder):
    """(install dir, files) pairs for every directory under folder, so config/<robot>/ keeps its layout."""
    pairs = []
    for root, _dirs, files in os.walk(folder):
        if files:
            pairs.append((os.path.join("share", package_name, root), [os.path.join(root, f) for f in files]))
    return pairs


setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["tests"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.py")),
        *tree("config"),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="SeonilChoi",
    maintainer_email="seonilchoi98@gmail.com",
    description="Perception layer of the humanoid stack",
    license="TODO",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "pose_judge = humanoid_perception.localization.judge_node:main",
            "stream_intervals = humanoid_perception.tools.stream_intervals:main",
            "marker_sheet = humanoid_perception.tools.marker_sheet:main",
            "record = humanoid_perception.tools.record:main",
        ],
    },
)
