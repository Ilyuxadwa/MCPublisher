import json
import os

from curl_cffi import requests, CurlMime, CurlHttpVersion

import utils



# ---------- Publishing ----------

def publish_all(mods, registered_mods, changelogs, directory, tokens, history):
    results = []
    for mod in mods:
        info = registered_mods.get(mod["mod_id"])
        if info is None:
            continue

        release = build_release(mod, info, changelogs, directory)
        for platform_name, upload in (("curseforge", upload_curseforge), ("modrinth", upload_modrinth)):
            project_id = info[f"{platform_name}_id"]
            if not project_id or not tokens[platform_name]:
                continue
            if utils.history_key(mod["file"], platform_name) in history:
                continue
            results.append(upload(tokens[platform_name], project_id, release, info[f"{platform_name}_deps"]))
    return results


def build_release(mod, info, changelogs, directory):
    version = mod["version"]
    changelog = ""
    entry = changelogs.get(mod["mod_id"], {}).get(version)
    if entry:
        changelog = utils.format_changelog(info["name"], entry["name"], version, entry["changes"])

    return {
        "file": mod["file"],
        "path": os.path.join(directory, mod["file"]),
        "name": utils.release_name(info["name"], version, mod["loader"], mod["mc_version"]),
        "version": version,
        "loader": mod["loader"],
        "mc_version": mod["mc_version"],
        "changelog": changelog,
    }



# ---------- Uploaders ----------

def upload_modrinth(token, project_id, release, dependencies):
    config = utils.platform("modrinth")

    project = requests.get(config["project_url"].format(project_id=project_id), impersonate="chrome")
    if project.ok:
        project_id = project.json()["id"]

    version_data = {
        "project_id": project_id,
        "name": release["name"],
        "version_number": release["version"],
        "changelog": release["changelog"],
        "version_type": "release",
        "loaders": [release["loader"].lower()],
        "game_versions": [release["mc_version"]],
        "featured": False,
        "file_parts": ["jar_file"],
        "primary_file": "jar_file",
        "dependencies": [{"project_id": dep, "dependency_type": "required"} for dep in dependencies if dep],
    }

    form = CurlMime()
    form.addpart(name="data", content_type="application/json", data=json.dumps(version_data).encode())
    form.addpart(name="jar_file", content_type="application/java-archive", filename=release["file"], local_path=release["path"])
    response = requests.post(
        config["upload_url"],
        headers={"Authorization": token},
        multipart=form,
        impersonate="safari",
        http_version=CurlHttpVersion.V1_1,
    )
    form.close()

    return read_response(response, release, "modrinth")


def upload_curseforge(token, project_id, release, dependencies):
    config = utils.platform("curseforge")

    metadata = {
        "changelog": release["changelog"],
        "changelogType": "markdown",
        "displayName": release["name"],
        "gameVersionNames": ["Client", "Server", release["mc_version"], utils.curseforge_loader(release["loader"])],
        "releaseType": "release",
    }
    valid_deps = [dep for dep in dependencies if dep]
    if valid_deps:
        metadata["relations"] = {"projects": [{"slug": dep, "type": "requiredDependency"} for dep in valid_deps]}

    form = CurlMime()
    form.addpart(name="metadata", content_type="application/json", data=json.dumps(metadata).encode())
    form.addpart(name="file", content_type="application/java-archive", filename=release["file"], local_path=release["path"])
    response = requests.post(
        config["upload_url"].format(project_id=project_id),
        headers={"X-Api-Token": token, "User-Agent": config["user_agent"]},
        multipart=form,
        impersonate="safari",
        http_version=CurlHttpVersion.V1_1,
    )
    form.close()

    return read_response(response, release, "curseforge")



# ---------- Responses ----------

def read_response(response, release, platform_name):
    label = utils.platform(platform_name)["label"]
    if not response.ok:
        return result("error", release, platform_name, utils.message("upload_failed", platform=label, status=response.status_code, body=response.text))

    try:
        file_id = response.json()["id"]
    except Exception:
        return result("error", release, platform_name, utils.message("upload_bad_response", platform=label, status=response.status_code, body=response.text[:300]))
    return result("success", release, platform_name, utils.message("upload_success", platform=label, file_id=file_id))


def result(level, release, platform_name, text):
    return {"level": level, "file": release["file"], "platform": platform_name, "text": text}
