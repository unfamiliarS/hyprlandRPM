#!/usr/bin/env python3
"""Render end-4 terminal templates from generated Material colors."""

import re
import sys
import tempfile
from pathlib import Path


def main():
    template, colors, output = map(Path, sys.argv[1:])
    values = dict(re.findall(r"^\$(\w+):\s*(#[0-9a-fA-F]{6});", colors.read_text(), re.M))
    source = template.read_text()

    def replace(match):
        name = match.group(1)
        if name not in values:
            raise ValueError(f"Missing color: {name}")
        return values[name]

    pattern = r"#\$(\w+) #"
    if template.suffix == ".conf":
        pattern += r"[^\r\n]*"
    source = re.sub(pattern, replace, source)
    if re.search(r"#\$\w+", source):
        raise ValueError("Unresolved terminal color")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / output.name
        staged.write_text(source)
        staged.replace(output)


if __name__ == "__main__":
    main()
