from setuptools import setup, find_packages

setup(
    name='disaster-relief-management',
    version='2.0.0',
    description='Disaster Relief Supply Management System',
    packages=find_packages('src'),
    package_dir={'': 'src'},
    python_requires='>=3.8',
    install_requires=[],
    entry_points={'console_scripts': [
        'disaster-relief-gui=disaster_relief.gui.main_window:main_gui',
        'disaster-relief-cli=disaster_relief.cli.interfaces:main',
    ]},
)
