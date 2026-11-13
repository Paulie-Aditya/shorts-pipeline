import importlib

STYLES = {"shorts": "styles.blocky", "horror": "styles.doodle", "history": "styles.flat",
          "horror_shorts": "styles.doodle_vertical",
          "history_shorts": "styles.flat_vertical"}


def get_style(name):
    if name not in STYLES:
        raise SystemExit(f"unknown style '{name}'. Use one of: {', '.join(STYLES)}")
    return importlib.import_module(STYLES[name]).STYLE
