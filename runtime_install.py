"""Pinned CPU runtime: official wheel first, official PyPI source fallback."""
import os
from pathlib import Path
import subprocess
import sys
VERSION='0.3.36'


def install(requirements):
    if requirements not in ('requirements-story.txt','requirements-lyrics.txt'):
        raise ValueError('Unsupported CPU runtime requirements')
    content=Path(requirements).read_text()
    if 'llama-cpp-python=='+VERSION not in content:
        raise ValueError('Runtime version differs from the reviewed pinned version')
    try:
        subprocess.run([sys.executable,'-m','pip','install','--retries','3','--timeout','30','-r',requirements],check=True,timeout=600)
        return
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
        print('::warning::Pinned CPU wheel unavailable; building the SAME version from the official PyPI source distribution.',flush=True)
    env=dict(os.environ,CMAKE_BUILD_PARALLEL_LEVEL='2',CMAKE_ARGS='-DGGML_BLAS=OFF -DGGML_NATIVE=OFF',FORCE_CMAKE='1')
    subprocess.run([sys.executable,'-m','pip','install','--index-url','https://pypi.org/simple',
        '--no-binary=llama-cpp-python','--retries','3','--timeout','30','llama-cpp-python=='+VERSION],
        check=True,timeout=1200,env=env)


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Specify the pinned runtime requirements file')
    install(sys.argv[1])
