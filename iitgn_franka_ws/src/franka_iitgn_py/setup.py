from glob import glob

from setuptools import find_packages, setup

package_name = 'franka_iitgn_py'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/examples', glob('examples/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='IITGN Robotics',
    maintainer_email='debojit.das@iitgn.ac.in',
    description='Python client for the IITGN Franka.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'franka_cli = franka_iitgn_py.cli:main',
            # Debojit's teleop tools (names kept)
            'franka_joint_telop = franka_iitgn_py.teleop.franka_joint_telop:main',
            'franka_cartesian_teleopv2 = franka_iitgn_py.teleop.franka_cartesian_teleopv2:main',
        ],
    },
)
