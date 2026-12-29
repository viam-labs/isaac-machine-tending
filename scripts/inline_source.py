#!/usr/bin/env python3
"""Print a module source ready for an inline module: its class name and MODEL line are taken from the inline
module's generated template (the platform identifies the module by them).

    # save the template first: read_inline_module_code on the new module, without the line-number prefixes
    python3 scripts/inline_source.py module/cell.py template_cell.py > cell_src.py
"""
import re
import sys

src, template = sys.argv[1], sys.argv[2]
text, tpl = open(src).read(), open(template).read()
cls = re.search(r"^class (\w+)\(", tpl, re.M)
model = re.search(r"^(\s+MODEL: ClassVar\[Model\] = .*)$", tpl, re.M)
if not cls or not model:
    sys.exit(f"no class or MODEL line in {template}")
text, n1 = re.subn(r"^class \w+\(Generic, EasyResource\):", f"class {cls.group(1)}(Generic, EasyResource):", text, count=1, flags=re.M)
text, n2 = re.subn(r"^\s+MODEL: ClassVar\[Model\] = .*$", model.group(1), text, count=1, flags=re.M)
if n1 != 1 or n2 != 1:
    sys.exit(f"no class or MODEL line to replace in {src}")
sys.stdout.write(text)
