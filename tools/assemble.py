"""Bundle the source into the one-file format that Violet Agent installs."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parts=[(root/"source"/name).read_text() for name in ("engine.py","assets.py","phone.py")]
(root/"main.py").write_text("#!/bin/python3\n"+"\n".join(parts))
(root/"web"/"engine.py").write_text(parts[0])
