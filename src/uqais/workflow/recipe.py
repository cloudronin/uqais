"""Recipes: which part runs in each step. A part is named, given as a Python class, or read from one pinned file."""
import hashlib
import json
import re
import tomllib
from contextlib import contextmanager
from functools import cache
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

from .engine import INTERFACE, SLOTS
from . import extra, v012

CALLS = dict(group=("group",), score=("score",), regions=("regions",), checks=("learn_checks", "proof_checks"),
             prove=("prove",), act=("act",))
DEFAULT = dict(group=v012.Group, score=v012.Score, regions=v012.Regions, checks=v012.Checks, prove=v012.Prove, act=v012.Act)
BUILT_IN = {"flat-score": extra.FlatScore, "guardrails-score": extra.GuardrailsScore, "tacr-score": extra.TacrScore,
            "declared-group": extra.DeclaredGroup, "warn-act": extra.WarnAct}


def digest(data):
    return hashlib.sha256(data).hexdigest()


@cache
def installed(group):
    """Parts or recipes that other installed packages offer, by name. Nothing is imported until one is used."""
    found = {}
    for e in metadata.entry_points(group=group):
        if e.name in found or e.name == "v012" or (group == "uqais.parts" and e.name in BUILT_IN):
            raise ValueError(f"two installed packages offer {e.name}")
        found[e.name] = e
    return found


def names():
    """Every part and recipe that can be chosen by name, and where it comes from."""
    from .. import __version__
    ours = f"uqais {__version__}"
    parts = [dict(name="v012", steps=list(SLOTS), source=ours)]
    parts += [dict(name=k, steps=serves(v), source=ours) for k, v in BUILT_IN.items()]
    for k, e in sorted(installed("uqais.parts").items()):
        parts.append(dict(name=k, steps=serves(e.load()), source=f"{e.dist.name} {e.dist.version}"))
    recipes = [dict(name="v012", source=ours)]
    recipes += [dict(name=k, source=f"{e.dist.name} {e.dist.version}") for k, e in sorted(installed("uqais.recipes").items())]
    return dict(parts=parts, recipes=recipes)


def serves(part):
    return [s for s in SLOTS if all(callable(getattr(part, c, None)) for c in CALLS[s])]


class FilePart:
    """One Python file, pinned by its hash, run in a separate locked-down process. For methods from outside.
    files: saved models or tables the part reads, each pinned as well and handed over as bytes."""

    def __init__(self, path, sha256=None, files=None):
        self.path = Path(path)
        if self.path.is_symlink() or not self.path.is_file():
            raise ValueError(f"missing or linked part file {self.path}")
        self.source = self.path.read_bytes()
        self.sha256 = digest(self.source)
        if sha256 is not None and sha256 != self.sha256:
            raise ValueError(f"{self.path.name}: SHA-256 mismatch")
        self.files = {}
        for name, f in (files or {}).items():
            f = f if isinstance(f, dict) else dict(path=f)
            where = self.path.parent / f["path"]
            if where.is_symlink() or not where.is_file():
                raise ValueError(f"missing or linked model file {f['path']}")
            data = where.read_bytes()
            if f.get("sha256", digest(data)) != digest(data):
                raise ValueError(f"{f['path']}: SHA-256 mismatch")
            self.files[name] = (str(f["path"]), data)

    def key(self):
        return ("file", self.sha256, *sorted((k, digest(v[1])) for k, v in self.files.items()))

    def __call__(self, **settings):
        from .worker import Remote
        return Remote(self, settings)


class Recipe:
    """parts: {step: part}. A part is a name, a class (or any callable that returns a part object), a FilePart, or a pair
    (part, settings). Steps left out use v0.12. One part given for several steps is one object, so it can share what it knows."""

    def __init__(self, name="v012", parts=None):
        self.name = name
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+=, -]*", name):
            raise ValueError("a recipe name uses letters, digits and . _ + = , -")
        self.parts = {}
        for slot, given in (parts or {}).items():
            if slot not in SLOTS:
                raise ValueError(f"no step called {slot}: use {', '.join(SLOTS)}")
            part, settings = given if isinstance(given, tuple) else (given, {})
            self.parts[slot] = (part, dict(settings))

    def swap(self, name, parts):
        return Recipe(name, {**self.parts, **parts})

    def resolve(self, slot):
        part, settings = self.parts.get(slot, ("v012", {}))
        source = None
        if isinstance(part, str):
            from .. import __version__
            if part == "v012":
                return DEFAULT[slot], settings, dict(part="v012", source=f"uqais {__version__}")
            if part in BUILT_IN:
                source, name, part = f"uqais {__version__}", part, BUILT_IN[part]
            elif part in installed("uqais.parts"):
                e = installed("uqais.parts")[part]
                source, name, part = f"{e.dist.name} {e.dist.version}", part, e.load()
            else:
                raise ValueError(f"no installed part called {part}. uqais parts lists them")
        elif isinstance(part, FilePart):
            source, name = f"sha256 {part.sha256}", part.path.name
        else:
            name = f"{getattr(part, '__module__', '?')}.{getattr(part, '__qualname__', type(part).__name__)}"
            top = name.split(".")[0]
            owner = metadata.packages_distributions().get(top, [None])[0]
            source = f"{owner} {metadata.version(owner)}" if owner else "python object"
        about = dict(part=name, source=source)
        if settings:
            about["settings"] = settings
        if isinstance(part, FilePart) and part.files:
            about["files"] = {k: digest(v[1]) for k, v in part.files.items()}
        return part, settings, about

    def describe(self):
        return dict(name=self.name, interface=INTERFACE, steps={s: self.resolve(s)[2] for s in SLOTS})

    def fingerprint(self):
        """Names every part, version, file and setting. The recipe's own name is left out."""
        return digest(json.dumps(self.describe()["steps"], sort_keys=True).encode())

    @contextmanager
    def open(self):
        made, step = {}, {}
        try:
            for slot in SLOTS:
                part, settings, about = self.resolve(slot)
                key = (part.key() if isinstance(part, FilePart) else id(part), json.dumps(settings, sort_keys=True, default=repr))
                if key not in made:
                    made[key] = part(**settings)
                    if str(getattr(made[key], "interface", INTERFACE)) != INTERFACE:
                        raise ValueError(f"{about['part']} was written for step interface {made[key].interface}, this is {INTERFACE}")
                missing = [c for c in CALLS[slot] if not callable(getattr(made[key], c, None))]
                if missing:
                    raise ValueError(f"{about['part']} cannot run the step {slot}: it has no {missing[0]}")
                step[slot] = made[key]
            yield SimpleNamespace(**step)
        finally:
            for part in made.values():
                if hasattr(part, "close"):
                    part.close()

    def save(self, folder):
        """Writes the recipe and every file it needs, so that it can be run again from that folder."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        lines = [f"name = {json.dumps(self.name)}", f'interface = "{INTERFACE}"', "", "[parts]"]
        for slot, (part, settings) in self.parts.items():
            if isinstance(part, FilePart):
                (folder / part.path.name).write_bytes(part.source)
                item = [f"file = {json.dumps(part.path.name)}", f'sha256 = "{part.sha256}"']
                for name, (path, data) in part.files.items():
                    (folder / Path(path).name).write_bytes(data)
                if part.files:
                    item.append("files = { " + ", ".join(f'{k} = {{ path = {json.dumps(Path(p).name)}, sha256 = "{digest(d)}" }}'
                                                         for k, (p, d) in part.files.items()) + " }")
            elif isinstance(part, str):
                item = [f"part = {json.dumps(part)}"]
            else:
                item = [f'python = {json.dumps(part.__module__ + ":" + part.__qualname__)}']
            if settings:
                item.append("settings = { " + ", ".join(f"{k} = {json.dumps(v)}" for k, v in settings.items()) + " }")
            lines.append(f"{slot} = {{ {', '.join(item)} }}")
        (folder / "recipe.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return folder / "recipe.toml"


def read_part(item, folder):
    """A part as a recipe file writes it: a name, or a table with part, file or python."""
    if isinstance(item, str):
        return item
    settings = item.get("settings", {})
    extra_keys = set(item) - {"part", "file", "python", "sha256", "files", "settings"}
    if extra_keys or sum(k in item for k in ("part", "file", "python")) != 1:
        raise ValueError("a part needs exactly one of part, file or python")
    if "file" in item:
        if "sha256" not in item:
            raise ValueError(f"{item['file']}: a part file in a recipe needs its sha256")
        return FilePart(Path(folder) / item["file"], item["sha256"], item.get("files")), settings
    if "python" in item:
        from importlib import import_module
        module, name = item["python"].split(":")
        part = import_module(module)
        for piece in name.split("."):
            part = getattr(part, piece)
        return part, settings
    return item["part"], settings


def load_recipe(ref):
    """A Recipe, the name of an installed one, or the path of a recipe file."""
    if isinstance(ref, Recipe):
        return ref
    if str(ref) == "v012":
        return Recipe()
    if str(ref) in installed("uqais.recipes"):
        found = installed("uqais.recipes")[str(ref)].load()
        found = found() if callable(found) else found
        if not isinstance(found, (Recipe, dict)):
            raise ValueError("recipe entry point must return a Recipe or a dict of parts")
        return found if isinstance(found, Recipe) else Recipe(str(ref), found)
    path = Path(ref)
    if path.suffix != ".toml" or not path.is_file():
        raise ValueError(f"no recipe called {ref}. uqais parts lists the installed ones, or give a recipe .toml file")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(raw) - {"name", "interface", "parts"} or str(raw.get("interface", INTERFACE)) != INTERFACE:
        raise ValueError(f"{path}: a recipe has name, interface \"{INTERFACE}\" and parts")
    return Recipe(raw.get("name", path.stem), {k: read_part(v, path.parent) for k, v in raw.get("parts", {}).items()})
