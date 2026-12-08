import setuptools

with open("README.md", "r") as f:
        long_description = f.read()

# Single source of truth for the version number
version = {}
with open("sinterbot/__init__.py") as f:
        exec(f.read(), version)

setuptools.setup(
        name='sinterbot',
        version=version['__version__'],
        author='cristoper',
        author_email='chris@catswhisker.xyz',
        url='https://github.com/cristoper/sinterbot',
        packages=['sinterbot', 'bin'],
        entry_points={
                'console_scripts': [
                        'sinterbot=bin.sinterbot:main',
                        ],
                },
        license='license.txt',
        description='A program to manage secret santa assignments.',
        long_description_content_type='text/markdown',
        long_description=long_description,
        python_requires='>=3.4',
        classifiers=[
                'Development Status :: 4 - Beta',
                'License :: OSI Approved :: MIT License',
                'Programming Language :: Python :: 3.5',
                ],
        extras_require={
                'dev': ['mypy']
                },
        )
