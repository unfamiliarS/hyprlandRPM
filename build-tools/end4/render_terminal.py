#!/usr/bin/env python3
"""Render end-4 terminal templates from generated Material colors."""

import re
import sys
import tempfile
from pathlib import Path
from string import Template


MC_COLORS = Template("""[core]
    _default_ = $onSurface;$surface
    selected = $onPrimary;$primary
    marked = $onSecondaryContainer;$secondaryContainer;bold
    markselect = $onTertiaryContainer;$tertiaryContainer;bold
    gauge = $onPrimary;$primary
    input = $onSurface;$surfaceContainerLowest
    inputunchanged = $onSurfaceVariant;$surfaceContainerLowest
    inputmark = $onPrimary;$primary
    disabled = $onSurfaceVariant;$surfaceContainerHigh
    reverse = $inverseOnSurface;$inverseSurface
    commandlinemark = $onPrimary;$primary
    header = $primary;$surface;bold
    inputhistory = $primary;$surfaceContainerLowest
    commandhistory = $primary;$surface
    shadow = $onSurfaceVariant;$surfaceContainerLowest

[dialog]
    _default_ = $onSurface;$surfaceContainerHigh
    dfocus = $onPrimary;$primary
    dhotnormal = $primary;$surfaceContainerHigh;underline
    dhotfocus = $onPrimary;$primary;underline
    dtitle = $primary;$surfaceContainerHigh;bold

[error]
    _default_ = $onErrorContainer;$errorContainer
    errdfocus = $onError;$error
    errdhotnormal = $onErrorContainer;$errorContainer;underline
    errdhotfocus = $onError;$error;underline
    errdtitle = $onErrorContainer;$errorContainer;bold

[filehighlight]
    directory = $onSurface;$surface;bold
    executable = $success;$surface;bold
    symlink = $tertiaryText;$surface;underline
    hardlink = $secondary;$surface;underline
    stalelink = $error;$surface;underline
    device = $primary;$surface;bold
    special = $tertiaryText;$surface;bold
    core = $error;$surface;bold
    temp = $onSurfaceVariant;$surface
    archive = $tertiaryText;$surface
    doc = $secondary;$surface
    source = $primary;$surface
    media = $success;$surface
    graph = $tertiaryText;$surface
    database = $primary;$surface;bold

[menu]
    _default_ = $onSurface;$surfaceContainerHigh
    menusel = $onPrimary;$primary
    menuhot = $primary;$surfaceContainerHigh;underline
    menuhotsel = $onPrimary;$primary;underline
    menuinactive = $onSurfaceVariant;$surfaceContainer

[popupmenu]
    _default_ = $onSurface;$surfaceContainerHigh
    menusel = $onPrimary;$primary
    menutitle = $primary;$surfaceContainerHigh;bold

[buttonbar]
    hotkey = $onPrimary;$primary;bold
    button = $onSurface;$surfaceContainerHigh

[statusbar]
    _default_ = $onSecondaryContainer;$secondaryContainer

[help]
    _default_ = $onSurface;$surfaceContainer
    helpitalic = $tertiaryText;$surfaceContainer;italic
    helpbold = $onSurface;$surfaceContainer;bold
    helplink = $primary;$surfaceContainer;underline
    helpslink = $onPrimary;$primary;underline
    helptitle = $primary;$surfaceContainer;bold

[editor]
    _default_ = $onSurface;$surface
    editbold = $primary;$surface;bold
    editmarked = $onPrimary;$primary
    editwhitespace = $onSurfaceVariant;$surface
    editnonprintable = $error;$surface
    editlinestate = $onSurfaceVariant;$surfaceContainer
    bookmark = $onTertiaryContainer;$tertiaryContainer
    bookmarkfound = $onSuccessContainer;$successContainer
    editrightmargin = $onSurfaceVariant;$surfaceContainerHigh
    editframe = $onSurfaceVariant;$surface
    editframeactive = $primary;$surface;bold
    editframedrag = $tertiaryText;$surface;bold

[viewer]
    _default_ = $onSurface;$surface
    viewbold = $primary;$surface;bold
    viewunderline = $tertiaryText;$surface;underline
    viewselected = $onPrimary;$primary

[diffviewer]
    added = $onSuccessContainer;$successContainer
    changedline = $onSecondaryContainer;$secondaryContainer
    changednew = $onSuccess;$success
    changed = $onTertiaryContainer;$tertiaryContainer
    removed = $onErrorContainer;$errorContainer
    error = $onError;$error;bold

""")


def render_mc_skin(values):
    source = Path("/usr/share/mc/skins/dark.ini").read_text()
    source = source.replace("[skin]\n", "[skin]\n    truecolors = true\n", 1)
    source = source.replace("description = Dark skin", "description = end-4 Dark")
    # Keep MC's line and widget glyphs while replacing all color sections.
    return source[:source.index("[core]")] + MC_COLORS.substitute(values) + source[source.index("[widget-panel]"):]


def render_template(template, values):
    source = template.read_text()

    def replace(match):
        name = match.group(1)
        if name not in values:
            raise ValueError(f"Missing color: {name}")
        return values[name]

    pattern = r"#\$(\w+) #"
    if template.suffix == ".conf":
        pattern += r"[^\r\n]*"
    source = re.sub(pattern, replace, source)
    if re.search(r"#\$\w+", source):
        raise ValueError("Unresolved terminal color")
    return source


def main():
    template, colors, output = sys.argv[1:]
    palette = Path(colors).read_text()
    values = dict(re.findall(r"^\$(\w+):\s*(#[0-9a-fA-F]{6});", palette, re.M))
    if template == "--mc":
        # The light theme's tertiary accent is too pale for small text.
        role = "tertiaryFixedDim" if "$darkmode: True;" in palette else "onTertiaryFixedVariant"
        values["tertiaryText"] = values[role]
        source = render_mc_skin(values)
    else:
        source = render_template(Path(template), values)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / output.name
        staged.write_text(source)
        staged.replace(output)


if __name__ == "__main__":
    main()
