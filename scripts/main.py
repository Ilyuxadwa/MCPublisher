from unified_ui.logger import Logger

import publisher
import utils



# ---------- Context ----------

logger = Logger()

# Current settings values; these are the defaults, replaced when saved ones load or Apply is pressed
settings = {
    "mods_dir": "assets/mods",
    "mod_file_format": "{mod_id}[{mod_version}]-{loader}({mc_version}).jar",
    "display_unknown_mods": True,
    "display_mods_without_changelog": True,
    "show_logs": True,
    "save_cache": True,
    "modrinth_token": "",
    "curseforge_token": "",
}

STATUS_DISPLAY_SETTINGS = {     # mod status -> setting that decides if it is shown ("ready" is always shown)
    "unknown": "display_unknown_mods",
    "no_changelog": "display_mods_without_changelog",
}

loaded_mods = []        # mod files found by the last scan
history = []            # "<file><platform suffix>" for every published file
registered_mods = {}    # mod_id -> {"name", "curseforge_id", "modrinth_id", "curseforge_deps", "modrinth_deps"}
changelogs = {}         # mod_id -> version -> {"name", "changes"}



# ---------- Start ----------

async def start(app):
    global registered_mods, changelogs, history

    utils.ensure_dir(settings["mods_dir"])
    registered_mods = utils.from_json(await app.load("registered_mods"))
    changelogs = utils.from_json(await app.load("changelogs"))
    history = await app.load("history", default=[])



# ---------- Settings ----------

def setting_changer(key):
    return lambda value: change_setting(key, value)


def change_setting(key, value):
    settings[key] = value
    if key == "mods_dir":
        utils.ensure_dir(value)



# ---------- Logging ----------

def log(level, text):
    getattr(logger, level)(text)



# ---------- Mod files ----------

def scan_mods():
    global loaded_mods

    logger.clear()
    loaded_mods, issues = utils.read_mod_files(settings["mods_dir"], settings["mod_file_format"])
    for level, text in issues:
        log(level, text)

    visible = []
    for mod in loaded_mods:
        status = mod_status(mod)
        display_setting = STATUS_DISPLAY_SETTINGS.get(status)
        if display_setting is None or settings[display_setting]:
            visible.append((mod, status))
    return visible


def mod_status(mod):
    if mod["mod_id"] not in registered_mods:
        return "unknown"
    if mod["version"] not in changelogs.get(mod["mod_id"], {}):
        return "no_changelog"
    return "ready"



# ---------- Registered mods ----------

def save_mod(app, mod_id, fields, is_new):
    if not mod_id or not fields["name"]:
        return utils.message("mod_id_and_name_required")
    if not fields["curseforge_id"] and not fields["modrinth_id"]:
        return utils.message("project_id_required")
    if is_new and mod_id in registered_mods:
        return utils.message("mod_exists")

    registered_mods[mod_id] = {
        "name": fields["name"],
        "curseforge_id": fields["curseforge_id"] or "",
        "modrinth_id": fields["modrinth_id"] or "",
        "curseforge_deps": (fields["curseforge_deps"] or "").split(),
        "modrinth_deps": (fields["modrinth_deps"] or "").split(),
    }
    app.page.run_task(save_registered_mods, app)
    return None


def mod_fields(mod_id):
    info = registered_mods[mod_id]
    return {
        "name": info["name"],
        "curseforge_id": info["curseforge_id"],
        "modrinth_id": info["modrinth_id"],
        "curseforge_deps": " ".join(info["curseforge_deps"]),
        "modrinth_deps": " ".join(info["modrinth_deps"]),
    }


def delete_mod(app, mod_id):
    if not mod_id:
        return utils.message("select_mod")
    if mod_id not in registered_mods:
        return utils.message("mod_not_found")

    del registered_mods[mod_id]
    app.page.run_task(save_registered_mods, app)
    return None



# ---------- Changelogs ----------

def save_changelog(app, mod_id, version, name, changes, is_new):
    if not mod_id or not version:
        return utils.message("mod_and_version_required")
    if is_new and version in changelogs.get(mod_id, {}):
        return utils.message("changelog_exists")

    changelogs.setdefault(mod_id, {})[version] = {"name": name or "", "changes": (changes or "").split("\n")}
    app.page.run_task(save_changelogs, app)
    return None


def changelog_fields(mod_id, version):
    entry = changelogs.get(mod_id, {}).get(version)
    if entry is None:
        return None
    return {"name": entry["name"], "changes": "\n".join(entry["changes"])}


def changelog_preview(mod_id, version, name, changes):
    if mod_id not in registered_mods:
        return None
    return utils.format_changelog(registered_mods[mod_id]["name"], name or "", version or "", (changes or "").split("\n"))


def delete_changelog(app, mod_id, version):
    if not mod_id or not version:
        return utils.message("mod_and_version_required")
    if version not in changelogs.get(mod_id, {}):
        return utils.message("changelog_not_found")

    del changelogs[mod_id][version]
    app.page.run_task(save_changelogs, app)
    return None



# ---------- History ----------

def history_lines():
    return [line for line in (utils.history_line(entry) for entry in history) if line]



# ---------- Storage ----------

async def save_registered_mods(app):
    await app.save("registered_mods", utils.to_json(registered_mods))


async def save_changelogs(app):
    await app.save("changelogs", utils.to_json(changelogs))


async def save_history(app):
    await app.save("history", history)



# ---------- Publishing ----------

def publish(app):
    logger.clear()
    if not loaded_mods:
        logger.error(utils.message("no_mods_loaded"))

    tokens = {"curseforge": settings["curseforge_token"], "modrinth": settings["modrinth_token"]}
    results = publisher.publish_all(loaded_mods, registered_mods, changelogs, settings["mods_dir"], tokens, history)
    for result in results:
        log(result["level"], f"{result['file']} {result['text']}")
        if result["level"] == "success" and settings["save_cache"]:
            history.append(utils.history_key(result["file"], result["platform"]))

    if settings["save_cache"]:
        app.page.run_task(save_history, app)
    return logger
