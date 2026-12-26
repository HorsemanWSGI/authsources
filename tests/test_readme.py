import re
from pathlib import Path


README = Path(__file__).parent.parent / "README.md"


def test_readme():
    """Its examples follow each other, and are executed together."""
    blocks = re.findall(
        r"^( *)```python\n(.*?)^ *```$", README.read_text("utf-8"),
        flags=re.M | re.S)
    assert blocks
    namespace = {}
    for indent, code in blocks:
        code = re.sub(f"^{indent}", "", code, flags=re.M)
        exec(compile(code, README.name, "exec"), namespace)
