from unified_ui import App, Settings, tools
import flet as ft

import info
import main
import utils



DIALOG_FONT = 12
TABLE_FONT = 24

ROW_COLORS = {      # mod status -> files table row color
    "ready": "#8df9b4",
    "unknown": "#f98d8d",
    "no_changelog": "#f9e18d",
}

tables = {}     # table name -> tools.Table on the current page, rebuilt with each page



# ---------- Shared helpers ----------

def icon_button(app, icon, kind, on_click, w=None, h=None):
    colors = {
        "main": (app.theme.button, app.theme.primary),
        "additional": (app.theme.button_additional, app.theme.secondary),
        "ok": (app.theme.ok_button, app.theme.background),
        "cancel": (app.theme.cancel_button, app.theme.background),
    }
    bgcolor, color = colors[kind]
    side = tools.adapt_width(app, w) if w is not None else tools.adapt_height(app, h)
    return ft.IconButton(icon, bgcolor=bgcolor, icon_color=color, icon_size=side * 0.5, width=side, height=side, padding=5, on_click=on_click)


def back_button(app, page):
    return app.alignment("rend", icon_button(app, ft.Icons.ARROW_BACK_ROUNDED, "main", lambda: app.navigate(page), h=10))


def message_text(app):
    return tools.primary_text(app, "", DIALOG_FONT)


def close_dialog_button(app, text="Close"):
    return tools.cancel_button(app, text, font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog())


def data_table(app, *columns, h):
    return tools.Table(app, TABLE_FONT).cols(*columns).heading_height(12).row_height(8).size(w=88, h=h)


def markdown_preview(app):
    style = ft.TextStyle(color=app.theme.primary)
    return ft.Markdown(
        value="",
        md_style_sheet=ft.MarkdownStyleSheet(p_text_style=style, h1_text_style=style, h3_text_style=style, h6_text_style=style, strong_text_style=style),
        width=tools.adapt_width(app, 40),
        height=tools.adapt_height(app, 42),
    )


def list_page(app, table, *buttons):
    app.add_element(back_button(app, "main_page"))
    app.add_element(app.alignment("rcenter", table.build(), h=56, expand=True))
    app.add_element(app.alignment("rcenter", *buttons, expand=True))


def changelog_form(app, inputs, preview, message, on_save):
    app.add_element(back_button(app, "changelogs_page"))
    app.add_element(app.alignment("rspace_between",
                        app.alignment("cspace_between", *inputs, w=48, h=60),
                        app.alignment("cspace_evenly",
                            ft.Container(content=preview, bgcolor=app.theme.entry, padding=tools.adapt_width(app, 4), width=tools.adapt_width(app, 48), height=tools.adapt_height(app, 50)),
                            app.alignment("rend",
                                message,
                                tools.cancel_button(app, "Close", w=10, h=8, font_size=DIALOG_FONT, on_click=lambda: app.navigate("changelogs_page")),
                                tools.ok_button(app, "Save", w=10, h=8, font_size=DIALOG_FONT, on_click=on_save),
                            expand=True),
                        w=48),
                    w=100, h=60))



# ---------- Table fillers ----------

def fill_files_table():
    table = tables["files"].clear()
    for mod, status in main.scan_mods():
        table.add_row(mod["mod_id"], mod["version"], mod["loader"], mod["mc_version"], color=ROW_COLORS[status])
    table.update()


def fill_mods_table():
    table = tables["mods"].clear()
    for mod_id, info in main.registered_mods.items():
        table.add_row(mod_id, info["name"], info["curseforge_id"], info["modrinth_id"])
    table.update()


def fill_changelogs_table():
    table = tables["changelogs"].clear()
    for mod_id, versions in main.changelogs.items():
        for version, entry in versions.items():
            table.add_row(mod_id, version, entry["name"])
    table.update()



# ---------- Main page actions ----------

def scan_mods(app):
    fill_files_table()
    if main.settings["show_logs"]:
        app.show_logs(main.logger)


def publish(app):
    logger = main.publish(app)
    if main.settings["show_logs"]:
        app.show_logs(logger)


def open_history(app):
    lines = main.history_lines() or [utils.message("history_empty")]
    app.open_dialog(tools.dialog(app,
        title="History",
        content=ft.Column([tools.primary_text(app, line, DIALOG_FONT) for line in lines], scroll=ft.ScrollMode.AUTO),
        actions=[close_dialog_button(app)],
        font_size=DIALOG_FONT))



# ---------- Mod dialogs ----------

def open_mod_dialog(app, editing):
    fields = {
        "name": tools.entry(app, "Mod Name", font_size=DIALOG_FONT, hint_text="Enter mod name"),
        "curseforge_id": tools.entry(app, "CurseForge ID", font_size=DIALOG_FONT, hint_text="Enter CurseForge ID"),
        "modrinth_id": tools.entry(app, "Modrinth ID", font_size=DIALOG_FONT, hint_text="Enter Modrinth ID"),
        "curseforge_deps": tools.entry(app, "Dependencies CurseForge Slugs", font_size=DIALOG_FONT, hint_text="Separate with [Space]"),
        "modrinth_deps": tools.entry(app, "Dependencies Modrinth ID", font_size=DIALOG_FONT, hint_text="Separate with [Space]"),
    }
    message = message_text(app)

    def fill_fields():
        if mod_id.value in main.registered_mods:
            for key, value in main.mod_fields(mod_id.value).items():
                fields[key].value = value

    def save():
        error = main.save_mod(app, mod_id.value, {key: field.value for key, field in fields.items()}, is_new=not editing)
        if error:
            message.value = error
            return
        fill_mods_table()
        app.page.pop_dialog()

    if editing:
        mod_id = tools.dropdown(app, list(main.registered_mods), label="Mod ID", font_size=DIALOG_FONT, on_select=fill_fields)
    else:
        mod_id = tools.entry(app, "Mod ID", font_size=DIALOG_FONT, hint_text="Enter mod ID")

    app.open_dialog(tools.dialog(app,
        title="Edit mod" if editing else "Add mod",
        content=app.alignment("ccenter", mod_id, *fields.values(), message),
        actions=[close_dialog_button(app), tools.ok_button(app, "Save" if editing else "Add", font_size=DIALOG_FONT, on_click=save)],
        font_size=DIALOG_FONT))


def open_delete_mod_dialog(app):
    mod_id = tools.dropdown(app, list(main.registered_mods), label="Mod ID", font_size=DIALOG_FONT)
    message = message_text(app)

    def delete():
        error = main.delete_mod(app, mod_id.value)
        if error:
            message.value = error
            return
        fill_mods_table()
        app.page.pop_dialog()

    app.open_dialog(tools.dialog(app,
        title="Delete mod",
        content=app.alignment("ccenter", mod_id, message),
        actions=[tools.ok_button(app, "Cancel", font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog()),
                 tools.cancel_button(app, "Delete", font_size=DIALOG_FONT, on_click=delete)],
        font_size=DIALOG_FONT))



# ---------- Changelog dialogs ----------

def open_delete_changelog_dialog(app):
    version = tools.dropdown(app, [], label="Version", font_size=DIALOG_FONT)
    message = message_text(app)

    def fill_versions():
        version.options = [tools.doption(app, v, font_size=DIALOG_FONT) for v in main.changelogs.get(mod_id.value, {})]

    def delete():
        error = main.delete_changelog(app, mod_id.value, version.value)
        if error:
            message.value = error
            return
        fill_changelogs_table()
        app.page.pop_dialog()

    mod_id = tools.dropdown(app, list(main.changelogs), label="Mod ID", font_size=DIALOG_FONT, on_select=fill_versions)

    app.open_dialog(tools.dialog(app,
        title="Delete changelog",
        content=app.alignment("ccenter", mod_id, version, message),
        actions=[tools.ok_button(app, "Cancel", font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog()),
                 tools.cancel_button(app, "Delete", font_size=DIALOG_FONT, on_click=delete)],
        font_size=DIALOG_FONT))



# ---------- Main page ----------

def main_ui(app):
    tables["files"] = data_table(app, "ID", "Version", "Loader", "Minecraft", h=54)

    app.add_element(app.alignment("rcenter", tables["files"].build(), h=62, expand=True))
    app.add_element(app.alignment("rcenter",
                        icon_button(app, ft.Icons.GET_APP_ROUNDED, "additional", lambda: scan_mods(app), w=6),
                        icon_button(app, ft.Icons.FORMAT_LIST_BULLETED_ROUNDED, "additional", lambda: app.navigate("mods_register_page"), w=7),
                        tools.main_button(app, "Publish", w=16, h=14, on_click=lambda: publish(app)),
                        icon_button(app, ft.Icons.EDIT_DOCUMENT, "additional", lambda: app.navigate("changelogs_page"), w=7),
                        icon_button(app, ft.Icons.HISTORY_ROUNDED, "additional", lambda: open_history(app), w=6),
                    expand=True))



# ---------- Mods page ----------

def mod_register_ui(app):
    tables["mods"] = data_table(app, "Mod ID", "Name", "CurseForge ID", "Modrinth ID", h=48)
    fill_mods_table()

    list_page(app, tables["mods"],
        icon_button(app, ft.Icons.ADD_ROUNDED, "ok", lambda: open_mod_dialog(app, editing=False), h=10),
        icon_button(app, ft.Icons.EDIT_ROUNDED, "additional", lambda: open_mod_dialog(app, editing=True), h=10),
        icon_button(app, ft.Icons.DELETE_FOREVER_ROUNDED, "cancel", lambda: open_delete_mod_dialog(app), h=10))



# ---------- Changelog pages ----------

def changelogs_ui(app):
    tables["changelogs"] = data_table(app, "Mod ID", "Version", "Update Name", h=48)
    fill_changelogs_table()

    list_page(app, tables["changelogs"],
        icon_button(app, ft.Icons.ADD_ROUNDED, "ok", lambda: app.navigate("changelog_adder_page"), h=10),
        icon_button(app, ft.Icons.EDIT_ROUNDED, "additional", lambda: app.navigate("changelog_editor_page"), h=10),
        icon_button(app, ft.Icons.DELETE_FOREVER_ROUNDED, "cancel", lambda: open_delete_changelog_dialog(app), h=10))


def changelog_adder_ui(app):
    changelog_editing_ui(app, editing=False)


def changelog_editor_ui(app):
    changelog_editing_ui(app, editing=True)


def changelog_editing_ui(app, editing):
    preview = markdown_preview(app)
    message = message_text(app)

    def update_preview():
        preview.value = main.changelog_preview(mod_id.value, version.value, name.value, changes.value) or ""

    def fill_fields():
        if editing:
            version.options = [tools.doption(app, v, font_size=DIALOG_FONT) for v in main.changelogs.get(mod_id.value, {})]
            saved = main.changelog_fields(mod_id.value, version.value)
            if saved:
                name.value, changes.value = saved["name"], saved["changes"]
        update_preview()

    def save():
        error = main.save_changelog(app, mod_id.value, version.value, name.value, changes.value, is_new=not editing)
        if error:
            message.value = error
            return
        app.navigate("changelogs_page")

    mod_id = tools.dropdown(app, list(main.registered_mods), label="Mod ID", w=48, h=10, font_size=DIALOG_FONT, on_select=fill_fields)
    if editing:
        version = tools.dropdown(app, [], label="Mod version", w=48, h=10, font_size=DIALOG_FONT, on_select=fill_fields)
    else:
        version = tools.entry(app, "Mod version", w=48, h=10, font_size=DIALOG_FONT, hint_text="Version", fit_parent_size=True, on_change=update_preview)
    name = tools.entry(app, "Update name", w=48, h=10, font_size=DIALOG_FONT, hint_text="Update name", fit_parent_size=True, on_change=update_preview)
    changes = tools.entry(app, "Changes list", w=48, h=30, font_size=DIALOG_FONT, hint_text="State all changes", multiline=True,
                          fit_parent_size=True, collapsed=True, content_padding=15, on_change=update_preview)

    changelog_form(app, [mod_id, version, name, changes], preview, message, save)



# ---------- App starting ----------

def build_settings():
    defaults = main.settings
    settings = Settings()

    app_category = settings.add_category("mcpublisher", "App Settings")
    app_category.add_directory("mods_dir", "Mods Directory", defaults["mods_dir"], on_change=main.setting_changer("mods_dir"))
    app_category.add_text("mod_file_format", "Mod file format", defaults["mod_file_format"], on_change=main.setting_changer("mod_file_format"))
    app_category.add_toggle("display_unknown_mods", "Display unknown mods", defaults["display_unknown_mods"], on_change=main.setting_changer("display_unknown_mods"))
    app_category.add_toggle("display_mods_without_changelog", "Display mods without changelog", defaults["display_mods_without_changelog"], on_change=main.setting_changer("display_mods_without_changelog"))
    app_category.add_toggle("show_logs", "Show logs", defaults["show_logs"], on_change=main.setting_changer("show_logs"))
    app_category.add_toggle("save_cache", "Save history", defaults["save_cache"], on_change=main.setting_changer("save_cache"))

    user_category = settings.add_category("user", "User Settings")
    user_category.add_text("modrinth_token", "Modrinth Token", defaults["modrinth_token"], on_change=main.setting_changer("modrinth_token"))
    user_category.add_text("curseforge_token", "CurseForge Token", defaults["curseforge_token"], on_change=main.setting_changer("curseforge_token"))

    return settings


def build():
    app = App()

    app.set_size("1/2")
    app.is_fixed_size(True)
    app.custom_settings(build_settings())
    app.set_version(info.VERSION)

    app.add_page("main_page", main_ui)
    app.add_page("mods_register_page", mod_register_ui)
    app.add_page("changelogs_page", changelogs_ui)
    app.add_page("changelog_adder_page", changelog_adder_ui)
    app.add_page("changelog_editor_page", changelog_editor_ui)

    app.set_async_next(main.start)
    app.run(info.APP_NAME)
