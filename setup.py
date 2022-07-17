from setuptools import setup, find_packages
from pathlib import Path

VERSION = '1.0.0'
DESCRIPTION = "A Python client for the Hotbit cryptocurrency exchange that works without an API key"
long_description = (Path(__file__).parent / "README.md").read_text()

setup(
    name="hb-client",
    version=VERSION,
    author="SAOSurvivor",
    url='https://github.com/SAOSurvivor/hb-client',
    description=DESCRIPTION,
    long_description=long_description,
    long_description_content_type='text/markdown',
    packages=find_packages(),
    install_requires=["pycryptodome", "anticaptchaofficial", "twocaptcha", "2captcha-python", "requests", "requestsWS", "undetected-chromedriver"],
    keywords=['hotbit', 'hb-client', 'api', 'crypto', 'exchange'],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Operating System :: Unix",
        "Operating System :: MacOS :: MacOS X",
        "Operating System :: Microsoft :: Windows",
    ]
)
