"""Shared helpers: read the PlantUML sequence diagrams and the compiled classes.
parse_calls() yields every call (solid arrow) as (diagram file, line, receiver class, method names)."""
import glob, os, re, subprocess

ENV = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS")}

def class_names(classes_dir):
    return {os.path.basename(p)[:-6]: p[len(classes_dir) + 1:-6].replace("/", ".")
            for p in glob.glob(f"{classes_dir}/hotel/**/*.class", recursive=True) if "$" not in p}

_cache = {}
def methods_of(classes_dir, fq):
    """Method names declared by the class, plus those inherited from its superclass and interfaces."""
    if fq in _cache:
        return _cache[fq]
    out = subprocess.run(["javap", "-p", "-cp", classes_dir, fq], capture_output=True, text=True, env=ENV).stdout
    lines = [l for l in out.splitlines() if l.strip() and not l.startswith("Compiled")]
    names = {m for l in lines[1:] for m in re.findall(r"(\w+)\(", l)}
    for sup in re.findall(r"(?:extends|implements) ([\w.$, ]+?)(?: \{|$)", lines[0]):
        for s in [x.strip() for x in sup.split(",")]:
            if s.startswith("hotel."):
                names |= methods_of(classes_dir, s)
    _cache[fq] = names
    return names

def parse_calls(uml_dir):
    for puml in sorted(glob.glob(f"{uml_dir}/2*.puml") + glob.glob(f"{uml_dir}/3*.puml")):
        text = open(puml).read()
        alias_cls = {a: c for c, a in re.findall(r'"<u>\w+ : (\w+)</u>" as (\w+)', text)}
        alias_cls.update({a: c for a, c in re.findall(r'"<u>(\w+) : (\w+)</u>"', text) if False})
        for line in text.splitlines():
            m = re.match(r"\s*(\w+) -> (\w+) : (.*)", line)        # solid arrows only (calls, not returns)
            if not m:
                continue
            cls = alias_cls.get(m.group(2))
            if cls is None:
                continue                                           # the receiver is the actor
            msg = re.sub(r'"[^"]*"', '""', m.group(3))
            yield os.path.basename(puml), line.strip(), cls, [n for n in re.findall(r"(\w+)\(", msg) if n != "new"]
