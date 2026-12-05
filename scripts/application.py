from unified_ui import App, Settings, tools
import flet as ft

import info
import main
import utils



DIALOG_FONT = 20       # text, fields and buttons of dialogs and the changelog form
DIALOG_W = 32          # width of dialog fields, percent of the work area width
TABLE_FONT = 22
BUTTON_H = 11          # height of the action buttons under the tables, percent of the work area height
FORM_W = 46            # width of each changelog form half, percent of the work area width

STATUS_PILLS = {    # mod status -> (label, theme color attribute, icon) of the files table status pill
    "ready": ("ready", "success_color", ft.Icons.CHECK_ROUNDED),
    "unknown": ("unknown", "error_color", ft.Icons.BLOCK_ROUNDED),
    "no_changelog": ("no changelog", "warning_color", ft.Icons.EDIT_NOTE_ROUNDED),
}

tables = {}     # table name -> tools.Table on the current page, rebuilt with each page



# ---------- Shared helpers ----------

def action_button(app, icon, kind, on_click, tooltip=None):
    # every square button under a table has the same size
    return tools.icon_button(app, icon, kind, on_click, h=BUTTON_H, tooltip=tooltip)


def back_button(app, page):
    return app.alignment("rstart", tools.icon_button(app, ft.Icons.ARROW_BACK_ROUNDED, "main", lambda: app.navigate(page), h=8), w=FORM_W * 2 + 4)


def message_text(app):
    return ft.Text("", color=app.theme.error_color, size=tools.adapt_font(app, DIALOG_FONT * 0.85), font_family=app.theme.font_family)


def close_dialog_button(app, text="Close"):
    return tools.cancel_button(app, text, font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog())


def dialog_body(app, *controls):
    # tight, so the dialog is only as tall as its fields
    return ft.Column(list(controls), tight=True, spacing=tools.adapt_px(app, 16), horizontal_alignment=ft.CrossAxisAlignment.CENTER)


def dialog_entry(app, label, hint):
    return tools.entry(app, label, w=DIALOG_W, font_size=DIALOG_FONT, hint_text=hint)


def dialog_dropdown(app, options, label, **kwargs):
    return tools.dropdown(app, options, label=label, w=DIALOG_W, font_size=DIALOG_FONT, **kwargs)


def data_table(app, *columns, h):
    return tools.Table(app, TABLE_FONT).cols(*columns).heading_height(9).row_height(8).size(w=FORM_W * 2 + 4, h=h)


def markdown_preview(app):
    style = ft.TextStyle(color=app.theme.primary)
    return ft.Markdown(
        value="",
        md_style_sheet=ft.MarkdownStyleSheet(p_text_style=style, h1_text_style=style, h3_text_style=style, h6_text_style=style, strong_text_style=style),
        expand=True,
    )


def page_column(app, *controls):
    return app.alignment("cstart", *controls, w=100, spacing=tools.adapt_height(app, 3), expand=True)


def list_page(app, table, *buttons):
    app.add_element(page_column(app,
        back_button(app, "main_page"),
        table.build(),
        app.alignment("rcenter", *buttons, spacing=tools.adapt_px(app, 16))))


def changelog_form(app, inputs, changes, preview, message, on_save):
    gap = tools.adapt_height(app, 2.5)
    fields = app.alignment("cstart", *inputs, changes, w=FORM_W, h=72, spacing=gap)
    preview_side = app.alignment("cstart",
        tools.card(app, ft.Column([tools.secondary_text(app, "PREVIEW", DIALOG_FONT * 0.7, bold=True), preview], spacing=gap, expand=True),
                   w=FORM_W, h=60, padding=tools.adapt_px(app, 24)),
        app.alignment("rend",
            message,
            tools.cancel_button(app, "Close", w=11, h=8, font_size=DIALOG_FONT, on_click=lambda: app.navigate("changelogs_page")),
            tools.ok_button(app, "Save", w=11, h=8, font_size=DIALOG_FONT, icon=ft.Icons.SAVE_ROUNDED, on_click=on_save),
            w=FORM_W, spacing=tools.adapt_px(app, 16)),
        w=FORM_W, h=72, spacing=gap)
    app.add_element(page_column(app,
        back_button(app, "changelogs_page"),
        app.alignment("rcenter", fields, preview_side, w=100, spacing=tools.adapt_width(app, 4))))



# ---------- Table fillers ----------

def fill_files_table():
    table = tables["files"].clear()
    for mod, status in main.scan_mods():
        text, color, icon = STATUS_PILLS[status]
        table.add_row(mod["mod_id"], mod["version"], mod["loader"], mod["mc_version"], tools.pill(table.app, text, getattr(table.app.theme, color), icon, font_size=20))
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
    spacing = tools.adapt_px(app, 10)
    app.open_dialog(tools.dialog(app,
        title="History",
        content=ft.Column([tools.primary_text(app, line, DIALOG_FONT) for line in lines], scroll=ft.ScrollMode.AUTO,
                          width=tools.adapt_width(app, DIALOG_W * 1.5), spacing=spacing,
                          # a scrolling column takes all the height it gets, so it is only as tall as its lines, up to a limit
                          height=min(len(lines) * (tools.adapt_font(app, DIALOG_FONT) * 1.5 + spacing), tools.adapt_height(app, 60))),
        actions=[close_dialog_button(app)],
        font_size=DIALOG_FONT))



# ---------- Mod dialogs ----------

def open_mod_dialog(app, editing):
    fields = {
        "name": dialog_entry(app, "Mod Name", "Enter mod name"),
        "curseforge_id": dialog_entry(app, "CurseForge ID", "Enter CurseForge ID"),
        "modrinth_id": dialog_entry(app, "Modrinth ID", "Enter Modrinth ID"),
        "curseforge_deps": dialog_entry(app, "Dependencies CurseForge Slugs", "Separate with [Space]"),
        "modrinth_deps": dialog_entry(app, "Dependencies Modrinth ID", "Separate with [Space]"),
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
        mod_id = dialog_dropdown(app, list(main.registered_mods), "Mod ID", on_select=fill_fields)
    else:
        mod_id = dialog_entry(app, "Mod ID", "Enter mod ID")

    app.open_dialog(tools.dialog(app,
        title="Edit mod" if editing else "Add mod",
        content=dialog_body(app, mod_id, *fields.values(), message),
        actions=[close_dialog_button(app), tools.ok_button(app, "Save" if editing else "Add", font_size=DIALOG_FONT, on_click=save)],
        font_size=DIALOG_FONT))


def open_delete_mod_dialog(app):
    mod_id = dialog_dropdown(app, list(main.registered_mods), "Mod ID")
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
        content=dialog_body(app, mod_id, message),
        actions=[tools.ok_button(app, "Cancel", font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog()),
                 tools.cancel_button(app, "Delete", font_size=DIALOG_FONT, on_click=delete)],
        font_size=DIALOG_FONT))



# ---------- Changelog dialogs ----------

def open_delete_changelog_dialog(app):
    version = dialog_dropdown(app, [], "Version")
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

    mod_id = dialog_dropdown(app, list(main.changelogs), "Mod ID", on_select=fill_versions)

    app.open_dialog(tools.dialog(app,
        title="Delete changelog",
        content=dialog_body(app, mod_id, version, message),
        actions=[tools.ok_button(app, "Cancel", font_size=DIALOG_FONT, on_click=lambda: app.page.pop_dialog()),
                 tools.cancel_button(app, "Delete", font_size=DIALOG_FONT, on_click=delete)],
        font_size=DIALOG_FONT))



# ---------- Main page ----------

def main_ui(app):
    tables["files"] = data_table(app, "ID", "Version", "Loader", "Minecraft", "Status", h=70)

    app.add_element(page_column(app,
        tables["files"].build(),
        app.alignment("rcenter",
            action_button(app, ft.Icons.GET_APP_ROUNDED, "additional", lambda: scan_mods(app), "Scan mods"),
            action_button(app, ft.Icons.FORMAT_LIST_BULLETED_ROUNDED, "additional", lambda: app.navigate("mods_register_page"), "Mods"),
            tools.ok_button(app, "Publish", w=18, h=BUTTON_H, font_size=26, icon=ft.Icons.UPLOAD_ROUNDED, on_click=lambda: publish(app)),
            action_button(app, ft.Icons.EDIT_DOCUMENT, "additional", lambda: app.navigate("changelogs_page"), "Changelogs"),
            action_button(app, ft.Icons.HISTORY_ROUNDED, "additional", lambda: open_history(app), "History"),
            spacing=tools.adapt_px(app, 16))))



# ---------- Mods page ----------

def mod_register_ui(app):
    tables["mods"] = data_table(app, "Mod ID", "Name", "CurseForge ID", "Modrinth ID", h=58)
    fill_mods_table()

    list_page(app, tables["mods"],
        action_button(app, ft.Icons.ADD_ROUNDED, "ok", lambda: open_mod_dialog(app, editing=False), "Add mod"),
        action_button(app, ft.Icons.EDIT_ROUNDED, "additional", lambda: open_mod_dialog(app, editing=True), "Edit mod"),
        action_button(app, ft.Icons.DELETE_FOREVER_ROUNDED, "cancel", lambda: open_delete_mod_dialog(app), "Delete mod"))



# ---------- Changelog pages ----------

def changelogs_ui(app):
    tables["changelogs"] = data_table(app, "Mod ID", "Version", "Update Name", h=58)
    fill_changelogs_table()

    list_page(app, tables["changelogs"],
        action_button(app, ft.Icons.ADD_ROUNDED, "ok", lambda: app.navigate("changelog_adder_page"), "Add changelog"),
        action_button(app, ft.Icons.EDIT_ROUNDED, "additional", lambda: app.navigate("changelog_editor_page"), "Edit changelog"),
        action_button(app, ft.Icons.DELETE_FOREVER_ROUNDED, "cancel", lambda: open_delete_changelog_dialog(app), "Delete changelog"))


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

    mod_id = tools.dropdown(app, list(main.registered_mods), label="Mod ID", w=FORM_W, font_size=DIALOG_FONT, on_select=fill_fields)
    if editing:
        version = tools.dropdown(app, [], label="Mod version", w=FORM_W, font_size=DIALOG_FONT, on_select=fill_fields)
    else:
        version = tools.entry(app, "Mod version", w=FORM_W, font_size=DIALOG_FONT, hint_text="e.g. 1.2.0", on_change=update_preview)
    name = tools.entry(app, "Update name", w=FORM_W, font_size=DIALOG_FONT, hint_text="Update name", on_change=update_preview)
    # fills the rest of the form, its label and text start at the top
    changes = tools.entry(app, "Changes list", w=FORM_W, font_size=DIALOG_FONT, hint_text="One change per line", multiline=True,
                          fit_parent_size=True, expand=True, align_label_with_hint=True, text_vertical_align=ft.VerticalAlignment.START,
                          on_change=update_preview)

    changelog_form(app, [mod_id, version, name], changes, preview, message, save)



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
    app.set_theme("Emerald")
    app.set_logo("assets/icon.png")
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
