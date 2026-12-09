#!/usr/bin/env python3
"""Checks the sequence diagrams against the compiled code: every participant class exists, and every
message (solid arrow) names a method that the RECEIVING class has (declared or inherited).
Usage: python3 scripts/check_diagram_consistency.py [classes-dir] [uml-dir]"""
import glob, re, sys
from sequence_calls import class_names, methods_of, parse_calls

classes_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
uml_dir = sys.argv[2] if len(sys.argv) > 2 else "docs/uml"
classes = class_names(classes_dir)

problems, checked = [], 0
for puml in sorted(glob.glob(f"{uml_dir}/2*.puml") + glob.glob(f"{uml_dir}/3*.puml")):
    for cls in re.findall(r"<u>\w+ : (\w+)</u>", open(puml).read()):
        if cls not in classes:
            problems.append(f"{puml}: unknown class {cls}")
for f, line, cls, names in parse_calls(uml_dir):
    for name in names:
        checked += 1
        if name not in methods_of(classes_dir, classes[cls]):
            problems.append(f"{f}: {cls} has no method {name}()  <- {line}")
print(f"{checked} messages checked against their receiving class in "
      f"{len(glob.glob(uml_dir + '/2*.puml') + glob.glob(uml_dir + '/3*.puml'))} sequence diagrams")
print("\n".join(problems) if problems else "All messages and classes match the code.")
sys.exit(1 if problems else 0)
