import json
import os

from parse import parse



# ---------- Config loading ----------

def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


MESSAGES = load_json("config/messages.json")
PLATFORMS = load_json("config/platforms.json")



# ---------- Config lookups ----------

def message(key, **values):
    if key not in MESSAGES:
        raise KeyError(f"No message mapped for '{key}'")
    return MESSAGES[key].format(**values)


def platform(name):
    if name not in PLATFORMS:
        raise KeyError(f"No platform mapped for '{name}'")
    return PLATFORMS[name]


def curseforge_loader(loader):
    return platform("curseforge")["loader_names"].get(loader.lower(), loader)



# ---------- Directories ----------

def ensure_dir(path):
    if path and not os.path.exists(path):
        os.makedirs(path)



# ---------- Mod files ----------

def read_mod_files(directory, mod_file_format):
    if not os.path.isdir(directory):
        return [], [("error", message("mods_dir_missing", directory=directory))]

    files = os.listdir(directory)
    if not files:
        return [], [("error", message("no_mods_found"))]

    mods, issues = [], []
    for file in files:
        if "-sources" in file or "-javadoc" in file:
            issues.append(("warn", message("not_a_mod_file", file=file)))
            continue

        parsed = parse(mod_file_format, file)
        if not parsed:
            issues.append(("error", message("bad_file_name", file=file)))
            continue

        mods.append({
            "file": file,
            "mod_id": parsed["mod_id"],
            "version": parsed["mod_version"],
            "loader": parsed["loader"],
            "mc_version": parsed["mc_version"],
        })
    return mods, issues



# ---------- History ----------

def history_key(file, platform_name):
    return file + platform(platform_name)["history_suffix"]


def history_line(entry):
    for info in PLATFORMS.values():
        if entry.endswith(info["history_suffix"]):
            return message("history_entry", file=entry.removesuffix(info["history_suffix"]), platform=info["label"])
    return None



# ---------- Storage format ----------

def to_json(value):
    return json.dumps(value)


def from_json(raw):
    return json.loads(raw) if raw else {}



# ---------- Formatting ----------

def format_changelog(mod_name, name, version, changes):
    lines = "".join(message("changelog_line", change=change) for change in changes)
    return message("changelog", name=name, version=version, mod_name=mod_name, changes=lines)


def release_name(mod_name, version, loader, mc_version):
    return message("release_name", mod_name=mod_name, version=version, loader=loader.capitalize(), mc_version=mc_version)
