"""Every local import in a Blender-side module must be declared in its CODE_DEPS,
otherwise the render cache key would miss code changes."""
import ast

from studio.rendering.worker import BLENDER_DIR, _declared_deps

LOCAL = ("lib", "envs", "scenes")


def test_local_imports_are_declared():
    problems = []
    for p in BLENDER_DIR.rglob("*.py"):
        rel = str(p.relative_to(BLENDER_DIR))
        if rel.startswith("probes/") or rel == "render_job.py" or p.name == "__init__.py":
            continue
        tree = ast.parse(p.read_text())
        used = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] in LOCAL:
                if node.module in LOCAL:  # "from lib import kit" -> lib/kit.py
                    used.update(f"{node.module}/{a.name}.py" for a in node.names)
                else:
                    used.add(node.module.replace(".", "/") + ".py")
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in LOCAL:
                        used.add(a.name.replace(".", "/") + ".py")
        missing = used - set(_declared_deps(rel))
        if missing:
            problems.append((rel, sorted(missing)))
    assert not problems, problems
