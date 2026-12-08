"""Assemble the portable executable, all dependencies, and a verified manifest."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile
import struct

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'package'
STAGE.mkdir(exist_ok=True)
DIST = ROOT / 'dist'
DIST.mkdir(exist_ok=True)


def copy_unique(path):
    target = STAGE / path.name
    if target.exists() and target.read_bytes() != path.read_bytes():
        raise RuntimeError('Conflicting runtime DLL: ' + path.name)
    shutil.copy2(path, target)


for path in (ROOT / 'build').rglob('*'):
    if path.is_file() and (path.suffix.lower() == '.dll' or path.name in ('kmd-generate.exe', 'ttanim-backend-check.exe')):
        copy_unique(path)

sdk = Path(os.environ['VULKAN_SDK'])
loaders = list(sdk.rglob('vulkan-1.dll'))
# Prefer the SDK's x64 loader; Bin32 is never shipped.
loaders = [p for p in loaders if 'bin32' not in str(p).lower() and 'x86' not in str(p).lower()]
if not loaders:
    system_loader = Path(os.environ['WINDIR']) / 'System32/vulkan-1.dll'
    if system_loader.is_file():
        loaders = [system_loader]
if not loaders:
    raise RuntimeError('Vulkan loader not found; a portable CPU fallback requires vulkan-1.dll.')
copy_unique(loaders[0])

# App-local Microsoft runtime dependencies, for a clean Windows installation.
vs = Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Microsoft Visual Studio/2022/Enterprise'
crt = sorted(vs.glob('VC/Redist/MSVC/*/x64/Microsoft.VC143.CRT'))
if crt:
    for path in crt[-1].glob('*.dll'):
        copy_unique(path)

licenses = STAGE / 'licenses'
licenses.mkdir(exist_ok=True)
shutil.copy2(ROOT / 'source/LICENSE', licenses / 'kimodo-Apache-2.0.txt')
shutil.copy2(ROOT / 'source/NOTICE', licenses / 'kimodo-NOTICE.txt')
shutil.copy2(ROOT / 'source/ggml/LICENSE', licenses / 'ggml-MIT.txt')
shutil.copy2(ROOT / 'scripts/patch_upstream.py', licenses / 'ggml-Windows-compatibility-patch.py')
for index, path in enumerate(sdk.rglob('*')):
    if path.is_file() and path.name.lower().startswith(('license', 'copyright')) and path.stat().st_size < 300000:
        shutil.copy2(path, licenses / f'vulkan-{index}-{path.name}')
shutil.copy2(ROOT / 'README.md', STAGE / 'README.md')

for required in ('kmd-generate.exe', 'ttanim-backend-check.exe', 'kimodo.dll', 'ggml.dll', 'ggml-base.dll', 'ggml-cpu.dll', 'ggml-vulkan.dll', 'vulkan-1.dll'):
    if not (STAGE / required).is_file():
        raise RuntimeError('Missing runtime component: ' + required)

# Remove SDK/build paths from PATH so smoke tests exercise only packaged DLLs.
env = dict(os.environ)
env['PATH'] = str(STAGE) + os.pathsep + str(Path(os.environ['WINDIR']) / 'System32')
result = subprocess.run([str(STAGE / 'kmd-generate.exe')], cwd=STAGE, env=env, capture_output=True, text=True, timeout=30)
assert result.returncode == 2, result.stderr
assert 'MOTION.gguf TEXT_BUNDLE PROMPT.txt FRAMES STEPS SEED OUTPUT_DIR' in result.stderr
result = subprocess.run([str(STAGE / 'ttanim-backend-check.exe'), '--cpu'], cwd=STAGE, env=env, capture_output=True, text=True, timeout=60)
assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
assert 'CPU backend: ready' in result.stdout
print(result.stdout)
result = subprocess.run([str(STAGE / 'ttanim-backend-check.exe')], cwd=STAGE, env=env, capture_output=True, text=True, timeout=60)
print('Vulkan probe:', result.returncode, result.stdout, result.stderr, flush=True)
assert result.returncode == 0, ('Vulkan discovery failure', result.returncode, result.stdout, result.stderr)

# Exercise the shipped conditioning protocol before publishing it.
probe = subprocess.run([str(STAGE / 'kmd-generate.exe'), '--capabilities'], capture_output=True, text=True, timeout=30)
assert probe.returncode == 0 and 'ttanim.pose-conditioning.v1' in probe.stdout
condition = ROOT / 'condition-test.bin'
raw = [0.] * (30 * 369)
mask = [0.] * len(raw)
mask[0] = 1.
header = struct.pack('<8sIIf', b'KMDPOSE1', 30, 369, 0.)
data = header + struct.pack('<%df' % len(raw), *raw) + struct.pack('<%df' % len(mask), *mask)
for payload, valid in [(data, True), (data[:-4], False), (b'BADMAGIC' + data[8:], False),
                       (data + b'x', False), (header + struct.pack('<f', float('nan')) + data[24:], False)]:
    condition.write_bytes(payload)
    check = subprocess.run([str(STAGE / 'kmd-generate.exe'), '--check-conditions', str(condition)], capture_output=True, timeout=30)
    assert (check.returncode == 0) == valid, check.stderr
print('Pose-conditioning protocol validation passed')

files = {}
for path in sorted(STAGE.rglob('*')):
    if path.is_file():
        files[path.relative_to(STAGE).as_posix()] = dict(size=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
tag = os.environ['RELEASE_TAG']
archive = DIST / f'kimodo-windows-x64-vulkan-{tag}.zip'
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as output:
    for path in sorted(STAGE.rglob('*')):
        if path.is_file():
            output.write(path, path.relative_to(STAGE).as_posix())
manifest = dict(schema=1, platform='windows-x64', version=tag, upstream_revision=os.environ['KIMODO_REVISION'],
                executable='kmd-generate.exe', backends=['vulkan', 'cpu'], features=['pose-conditioning-v1'],
                archive=dict(name=archive.name, size=archive.stat().st_size, sha256=hashlib.sha256(archive.read_bytes()).hexdigest()), files=files)
(DIST / 'runtime-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print('Packaged:', archive.name, archive.stat().st_size, 'bytes')
