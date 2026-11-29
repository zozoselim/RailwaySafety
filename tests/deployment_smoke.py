"""Integration check for src-only deployment and a freshly installed wheel."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    expected = hashlib.sha256((root / "src/assets/best.pt").read_bytes()).hexdigest()
    image = str(args.image.resolve())
    with tempfile.TemporaryDirectory(prefix="railway-deployment-") as temporary:
        work = Path(temporary)
        component = work / "components/RailwaySafety"
        shutil.copytree(root / "src", component / "src", ignore=shutil.ignore_patterns("__pycache__"))
        installed = work / "installed"
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--target",
                        str(installed), str(args.wheel.resolve())], check=True)
        for folder, module in [(component, "src.utils.inference"),
                               (installed, "novavision.package.utils.inference")]:
            code = """
import base64, hashlib, importlib, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
os.environ.pop('RAILWAY_SAFETY_MODEL_PATH', None)
m = importlib.import_module(sys.argv[2])
assert Path(m.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())
assert hashlib.sha256(m.MODEL_PATH.read_bytes()).hexdigest() == sys.argv[3]
result = json.loads(m.detect(base64.b64encode(Path(sys.argv[4]).read_bytes()).decode(), device='cpu'))
assert result['image_width'] > 0 and result['image_height'] > 0
assert result['detections'], 'Expected a defect in the supplied regression example'
print(json.dumps({'module':sys.argv[2], 'model':str(m.MODEL_PATH), 'result':result}))
"""
            subprocess.run([sys.executable, "-c", code, str(folder), module, expected, image],
                           cwd=work, check=True)
    print("Source-only deployment and installed wheel: real model inference passed.")


if __name__ == "__main__":
    main()
