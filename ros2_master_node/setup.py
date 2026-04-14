from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'ros2_master_node'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ubuntu',
    maintainer_email='ubuntu@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "fleet_manager_node = ros2_master_node.fleet_manager_node:main",
            "command_router_node = ros2_master_node.command_router_node:main",
            "web_bridge_node = ros2_master_node.web_bridge_node:main",
        ],
    },
)
