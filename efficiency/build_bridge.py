import json
from pathlib import Path
import subprocess
import sys

agent = Path(sys.argv[1]).resolve()
build = Path(sys.argv[2]).resolve()
build.mkdir(exist_ok=True)
crate = json.dumps(str(agent / 'crates/nekko-loop'))
source = json.dumps(str(Path(__file__).with_name('bridge.rs').resolve()))
(build/'Cargo.toml').write_text(f'''[package]
name="bench-bridge"
version="0.1.0"
edition="2024"
[workspace]
[[bin]]
name="bridge"
path={source}
[dependencies]
nekko-loop={{path={crate}}}
serde_json="1"
tokio={{version="1",features=["rt","macros"]}}
''')
subprocess.run(['cargo','build','--offline'],cwd=build,check=True)
