<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/MCPublisher/banner.svg" alt="MCPublisher — publish Minecraft mods to Modrinth and CurseForge in one click" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/about.svg" alt="About" width="100%"></a>
</p>

MCPublisher is an easy way to publish Minecraft mods with different versions to Modrinth and CurseForge at the same time. Drop your built `.jar` files into one folder, register each mod once, write a changelog for the version, and upload every file to both platforms with one click. MCPublisher remembers what was already published, so nothing is uploaded twice.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/MCPublisher/mcp_1.jpg" alt="Check all mods" width="48%"></a>&nbsp;&nbsp;&nbsp;
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/MCPublisher/mcp_2.jpg" alt="Register every mod once" width="48%"></a>
  <br><br>
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/MCPublisher/mcp_3.jpg" alt="Write nice changelogs" width="48%"></a>&nbsp;&nbsp;&nbsp;
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/MCPublisher/mcp_4.jpg" alt="And finally upload with one click" width="48%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/features.svg" alt="Features" width="100%"></a>
</p>

- **Two platforms at once** — upload to Modrinth and CurseForge in one click.
- **Many versions** — publish builds for different loaders (Fabric, Forge, NeoForge, Quilt) and Minecraft versions together.
- **Automatic file reading** — mod ID, version, loader and Minecraft version are read from the file name.
- **Register once** — save each mod's name, project IDs and dependencies for both platforms.
- **Changelogs** — write a changelog per version with a live Markdown preview.
- **Status check** — see which files are ready, unknown or still missing a changelog.
- **Upload history** — already published files are skipped.
- **Logs** — see every step and error in the log dialog.
- **Unified look** — built with [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) and its themes.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/installation.svg" alt="Installation" width="100%"></a>
</p>

Requires **Windows**.

1. Download `MCPublisher <version>.exe` from the **Assets** of the **[latest release](https://github.com/Ilyuxadwa/MCPublisher/releases/latest)**.
2. Put it in its own folder, for example `Documents\MCPublisher`, and run it. The app is portable: no setup, it starts right away.
3. If Windows SmartScreen says it protected your PC, click **More info** → **Run anyway**. The app is not signed with a paid certificate, so Windows does not know it yet.

### First steps

1. Open the settings and add your **Modrinth** and **CurseForge** API tokens.
2. Put your mod files into `assets\mods\` next to the `.exe`, or choose another folder in the settings. By default the file names must follow this format (you can change it in the settings):

```
{mod_id}[{mod_version}]-{loader}({mc_version}).jar
```

For example: `my_mod[1.2.0]-fabric(1.21.4).jar`.

3. Register each new mod, write a changelog for its version and press the upload button.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/developers_guide.svg" alt="Developers Guide" width="100%"></a>
</p>

Want to add a platform, a loader or fix a bug? Contributions are welcome.

### Setup

Requires **Python 3.14+** and **Git**.

1. **Fork** this repository on GitHub (the **Fork** button at the top right).
2. Clone your fork and install the dependencies:

```bash
git clone https://github.com/<your-username>/MCPublisher.git
cd MCPublisher
pip install -r requirements.txt
```

This also installs [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) from its GitHub release.

3. Run the app:

```bash
python __init__.py
```

### Making a change

1. Create a branch for your change:

```bash
git checkout -b my-change
```

2. Make your changes and check them in the app.
3. Commit and push them to your fork:

```bash
git add .
git commit -m "Add Quilt dependency types"
git push origin my-change
```

4. On GitHub, open a **pull request** from your branch to `main` of [Ilyuxadwa/MCPublisher](https://github.com/Ilyuxadwa/MCPublisher). Describe what you changed and why, and how you tested it.

Never commit your API tokens or your mod files.

### Repository layout

```
MCPublisher/
├── __init__.py         # launcher, starts the app from scripts/
├── scripts/            # all Python code
│   ├── application.py  # UI pages, tables and dialogs
│   ├── main.py         # app context, settings, mods, changelogs and history
│   ├── publisher.py    # builds releases and uploads them to the platforms
│   ├── utils.py        # config loading and helpers
│   └── info.py         # app name and version
├── config/
│   ├── platforms.json  # API URLs and loader names of each platform
│   └── messages.json   # all messages shown to the user
├── assets/
│   ├── icon.png        # app icon
│   └── mods/           # default folder for mod files to publish
└── pyproject.toml      # project info and Flet build settings
```

All paths (`config/...`, `assets/...`) are relative to the project root; the launcher switches to it, so `python __init__.py` works from any folder. Dependencies go one way: `__init__.py` → `application.py` / `main.py` → feature modules → `utils.py`. Feature modules never import `main`.

### Adding features

- **New platform** — add its URLs and settings to `config/platforms.json`, write an `upload_<platform>` function in `publisher.py` and add it to the platform list in `publish_all`, then add its token to `settings` in `main.py` and to the settings dialog in `application.py`.
- **New loader** — add it to `loader_names` in `config/platforms.json`.
- **New message** — add it to `config/messages.json` and show it with `utils.message(key)`.
- **New setting** — add the default to `settings` in `main.py` and the field to the settings dialog in `application.py`.
- **New feature module** — create `scripts/<feature>.py`, put tunable values in `config/` and load them through `utils.py`, then wire it up in `main.py`.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/stay_with_us.svg" alt="Stay with us" width="100%"></a>
</p>

<p align="center">
  <a href="https://discord.gg/AHPcRheFX9"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/discord.svg" alt="Join the Discord" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://ko-fi.com/IleafDevelopment"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/kofi.svg" alt="Support me on Ko-fi" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://github.com/Ilyuxadwa/MCPublisher"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/github.svg" alt="Leave a star on GitHub" height="56"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/license.svg" alt="License" width="100%"></a>
</p>

MCPublisher is released under the [MIT License](LICENSE). © 2026 Ilyuxadwa
