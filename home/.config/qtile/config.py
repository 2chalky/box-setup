#           /\
#          /**\
#         /****\   /\               2chalky
#        /      \ /**\              https://codeberg.org/2chalky
#       /  /\    /    \
#      /  /  \  /      \
#     /  /    \/ /\     \
#    /  /      \/  \/\   \
# __/__/_______/___/__\___
# Qtile on X11.

# Copyright (c) 2010 Aldo Cortesi
# Copyright (c) 2010, 2014 dequis
# Copyright (c) 2012 Randall Ma
# Copyright (c) 2012-2014 Tycho Andersen
# Copyright (c) 2012 Craig Barnes
# Copyright (c) 2013 horsik
# Copyright (c) 2013 Tao Sauvage
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import os
import re
import subprocess
from libqtile import bar, extension, hook, layout, qtile, widget
from libqtile.log_utils import logger

# Override /etc/environment so GTK/Qt apps spawned from Qtile stay on Dracula.
os.environ["GTK_THEME"] = "Dracula"
os.environ["QT_QPA_PLATFORMTHEME"] = "qt5ct"
os.environ["QT_STYLE_OVERRIDE"] = "kvantum"
os.environ["XCURSOR_THEME"] = "Dracula-cursors"
os.environ["XCURSOR_SIZE"] = "24"
os.environ["EDITOR"] = "nvim"
os.environ["VISUAL"] = "nvim"
from libqtile.config import Click, Drag, Group, Key, KeyChord, Match, ScratchPad, Screen
from libqtile.lazy import lazy
import colors
from temps import HwmonTemps


class LaunchBar(widget.LaunchBar):
    """Stock LaunchBar sits a couple of pixels low in the bar."""

    defaults = [
        ("y_nudge", -3, "Vertical icon shift in pixels (negative is up)."),
    ]

    def __init__(self, **config):
        super().__init__(**config)
        self.add_defaults(LaunchBar.defaults)

    def _configure(self, qtile, pbar):
        super()._configure(qtile, pbar)
        self.icon_padding += self.y_nudge

mod = "mod4"              # Sets mod key to SUPER/WINDOWS
myTerm = "kitty"          # My terminal of choice
myFiles= "thunar"          # My File explorer of choice
myBrowser = "brave-origin"       # My browser of choice
myEditor = "kitty -e nvim"

# Allows you to input a name when adding treetab section.
@lazy.layout.function
def add_treetab_section(layout):
    prompt = qtile.widgets_map["prompt"]
    prompt.start_input("Section name: ", layout.add_section)

# A function for hide/show all the windows in a group
@lazy.function
def minimize_all(qtile):
    for win in qtile.current_group.windows:
        if hasattr(win, "toggle_minimize"):
            win.toggle_minimize()
           
# A function for toggling between MAX and MONADTALL layouts
@lazy.function
def maximize_by_switching_layout(qtile):
    current_layout_name = qtile.current_group.layout.name
    if current_layout_name == 'monadtall':
        qtile.current_group.layout = 'max'
    elif current_layout_name == 'max':
        qtile.current_group.layout = 'monadtall'


def _drop_size_increments(win):
    hints = getattr(win, "hints", None)
    if not isinstance(hints, dict):
        return
    hints["width_inc"] = None
    hints["height_inc"] = None
    hints["base_width"] = 0
    hints["base_height"] = 0


def _clear_fake_maximized(win):
    """Brave sets MAXIMIZED_* on a tiled window. Chromium then ignores later resizes."""
    if win is None:
        return
    if getattr(win, "maximized", False) or getattr(win, "fullscreen", False):
        return
    inner = getattr(win, "window", None)
    core = getattr(getattr(win, "qtile", None), "core", None)
    if inner is None or core is None:
        return
    try:
        atoms = core.conn.atoms
        drop = {
            int(atoms["_NET_WM_STATE_MAXIMIZED_HORZ"]),
            int(atoms["_NET_WM_STATE_MAXIMIZED_VERT"]),
        }
        state = list(inner.get_property("_NET_WM_STATE", "ATOM", unpack=int) or [])
        new = [a for a in state if int(a) not in drop]
        if new != state:
            inner.set_property("_NET_WM_STATE", new)
    except Exception:
        logger.exception("clear fake maximized")


def _kick_window_size(win):
    """Brave/Chromium often ignore one ConfigureWindow. Nudge size so they relayout."""
    if win is None or getattr(win, "floating", False):
        return
    _drop_size_increments(win)
    _clear_fake_maximized(win)
    try:
        x, y, w, h = win.x, win.y, win.width, win.height
        bw = getattr(win, "borderwidth", 0)
        bc = getattr(win, "bordercolor", None)
        inner = getattr(win, "window", None)
        if inner is not None and w > 1:
            inner.configure(x=x, y=y, width=w - 1, height=h)
            inner.configure(x=x, y=y, width=w, height=h)
        win.place(x, y, w, h, bw, bc)
        if hasattr(win, "send_configure_notify"):
            win.send_configure_notify(x, y, w, h)
    except Exception:
        logger.exception("kick window size")


@lazy.function
def grow_layout(qtile):
    layout = qtile.current_layout
    name = getattr(layout, "name", "")
    if name in ("bsp", "columns") and hasattr(layout, "grow_left"):
        layout.grow_left()
        return
    if hasattr(layout, "grow"):
        layout.grow()
    win = qtile.current_window
    _kick_window_size(win)
    try:
        qtile.current_group.layout_all()
    except Exception:
        pass
    _kick_window_size(win)


@lazy.function
def shrink_layout(qtile):
    layout = qtile.current_layout
    name = getattr(layout, "name", "")
    if name in ("bsp", "columns") and hasattr(layout, "grow_right"):
        layout.grow_right()
        return
    if hasattr(layout, "shrink"):
        layout.shrink()
    win = qtile.current_window
    _kick_window_size(win)
    try:
        qtile.current_group.layout_all()
    except Exception:
        pass
    _kick_window_size(win)


@lazy.function
def resize_window(qtile, w, h):
    """Live-resize: tiled MonadTall/Wide split, otherwise float like Windows."""
    win = qtile.current_window
    if win is None:
        return
    w = max(80, int(w))
    h = max(80, int(h))
    layout = qtile.current_group.layout
    name = getattr(layout, "name", "")
    if win.floating or name not in ("monadtall", "monadwide"):
        if not win.floating:
            win.floating = True
        win.set_size_floating(w, h)
        return
    rect = getattr(layout, "screen_rect", None) or qtile.current_screen.get_rect()
    try:
        idx = layout.clients.index(win)
    except (ValueError, AttributeError):
        idx = 0
    if name == "monadtall":
        if idx == 0:
            layout.set_ratio(w / max(rect.width, 1))
        elif len(layout.clients) == 2:
            layout.set_ratio(1.0 - w / max(rect.width, 1))
        else:
            sizes = getattr(layout, "relative_sizes", None)
            si = idx - 1
            if sizes and 0 <= si < len(sizes):
                sizes[si] = max(0.08, h / max(rect.height, 1))
                total = sum(sizes) or 1.0
                layout.relative_sizes = [s / total for s in sizes]
                qtile.current_group.layout_all()
    else:
        if idx == 0:
            layout.set_ratio(h / max(rect.height, 1))
        elif len(layout.clients) == 2:
            layout.set_ratio(1.0 - h / max(rect.height, 1))
        else:
            sizes = getattr(layout, "relative_sizes", None)
            si = idx - 1
            if sizes and 0 <= si < len(sizes):
                sizes[si] = max(0.08, w / max(rect.width, 1))
                total = sum(sizes) or 1.0
                layout.relative_sizes = [s / total for s in sizes]
                qtile.current_group.layout_all()
    _kick_window_size(win)

keys = [
    # The essentials
    Key([mod], "Return", lazy.spawn(myTerm), desc="Terminal"),
    Key([mod, "shift"], "f", lazy.spawn(myFiles), desc="File Explorer"),
    Key([mod], "g", lazy.spawn("steam-bigpicture-restart"), desc="Restart Steam Big Picture"),
    Key([mod, "shift"], "g", lazy.spawn("steam-bigpicture-restart"), desc="Restart Steam Big Picture"),
    Key([mod, "shift"], "Return", lazy.spawn("rofi -show drun -show-icons"), desc='Run Launcher'),
    Key([mod], "w", lazy.spawn(myBrowser), desc='Web browser'),
    Key([mod], "b", lazy.hide_show_bar(position='all'), desc="Toggles the bar to show/hide"),
    Key([mod], "Tab", lazy.next_layout(), desc="Toggle between layouts"),
    Key([mod, "shift"], "c", lazy.window.kill(), desc="Kill focused window"),
    Key([mod, "shift"], "r", lazy.reload_config(), desc="Reload the config"),
    Key([mod, "shift"], "q", lazy.spawn("dm-logout -r"), desc="Logout menu"),
    Key([mod], "r", lazy.spawncmd(), desc="Spawn a command using a prompt widget"),
    Key([mod, "shift"], "T", lazy.spawn("conky-toggle"), desc="Conky toggle on/off"),
    
    # Switch between windows
    # Some layouts like 'monadtall' only need to use j/k to move
    # through the stack, but other layouts like 'columns' will
    # require all four directions h/j/k/l to move around.
    Key([mod], "h", lazy.layout.left(), desc="Move focus to left"),
    Key([mod], "l", lazy.layout.right(), desc="Move focus to right"),
    Key([mod], "j", lazy.layout.down(), desc="Move focus down"),
    Key([mod], "k", lazy.layout.up(), desc="Move focus up"),
    Key([mod], "space", lazy.layout.next(), desc="Move window focus to other window"),

    # Move windows between left/right columns or move up/down in current stack.
    # Moving out of range in Columns layout will create new column.
    Key([mod, "shift"], "h",
        lazy.layout.shuffle_left(),
        lazy.layout.move_left().when(layout=["treetab"]),
        desc="Move window to the left/move tab left in treetab"),

    Key([mod, "shift"], "l",
        lazy.layout.shuffle_right(),
        lazy.layout.move_right().when(layout=["treetab"]),
        desc="Move window to the right/move tab right in treetab"),

    Key([mod, "shift"], "j",
        lazy.layout.shuffle_down(),
        lazy.layout.section_down().when(layout=["treetab"]),
        desc="Move window down/move down a section in treetab"
    ),
    Key([mod, "shift"], "k",
        lazy.layout.shuffle_up(),
        lazy.layout.section_up().when(layout=["treetab"]),
        desc="Move window downup/move up a section in treetab"
    ),

    # Toggle between split and unsplit sides of stack.
    # Split = all windows displayed
    # Unsplit = 1 window displayed, like Max layout, but still with
    # multiple stack panes
    Key([mod, "shift"], "space", lazy.layout.toggle_split(), desc="Toggle between split and unsplit sides of stack"),

    # Treetab prompt
    Key([mod, "shift"], "a", add_treetab_section, desc='Prompt to add new section in treetab'),

    # Grow/shrink windows left/right. 
    # This is mainly for the 'monadtall' and 'monadwide' layouts
    # although it does also work in the 'bsp' and 'columns' layouts.
    Key([mod], "equal", grow_layout(), desc="Grow window"),
    Key([mod], "minus", shrink_layout(), desc="Shrink window"),

    # Grow windows up, down, left, right.  Only works in certain layouts.
    # Works in 'bsp' and 'columns' layout.
    Key([mod, "control"], "h", lazy.layout.grow_left(), desc="Grow window to the left"),
    Key([mod, "control"], "l", lazy.layout.grow_right(), desc="Grow window to the right"),
    Key([mod, "control"], "j", lazy.layout.grow_down(), desc="Grow window down"),
    Key([mod, "control"], "k", lazy.layout.grow_up(), desc="Grow window up"),
    Key([mod], "n", lazy.layout.normalize(), desc="Reset all window sizes"),
    Key([mod], "m", lazy.layout.maximize(), desc='Toggle between min and max sizes'),
    Key([mod], "t", lazy.window.toggle_floating(), desc='toggle floating'),
    Key([mod], "f", maximize_by_switching_layout(), lazy.window.toggle_fullscreen(), desc='toggle fullscreen'),
    # MX Master wheel button sends this through Mouser. In-process so one press
    # swaps once; spawning qtspace raced when the button was pressed twice.
    Key([mod], "z", maximize_by_switching_layout(), desc="Swap MonadTall and Max"),
    Key([mod, "shift"], "m", minimize_all(), desc="Toggle hide/show all windows on current group"),

    # Switch focus of monitors
    Key([mod], "period", lazy.next_screen(), desc='Move focus to next monitor'),
    Key([mod], "comma", lazy.prev_screen(), desc='Move focus to prev monitor'),
    
    Key([mod], "e", lazy.spawn(myEditor), desc="Neovim"),
    # Dmenu/rofi scripts launched using the key chord SUPER+p followed by 'key'
    KeyChord([mod], "p", [
        Key([], "p", lazy.spawn("2c-hub -r"), desc='List 2c scripts'),
        Key([], "h", lazy.spawn("2c-hub --extra -r"), desc='List other 2c scripts'),
        Key([], "c", lazy.spawn("dtos-colorscheme -r"), desc='Choose color scheme'),
        Key([], "e", lazy.spawn("dm-confedit -r"), desc='Choose a config file to edit'),
        Key([], "g", lazy.spawn("steam-bigpicture-restart"), desc='Restart Steam Big Picture'),
        Key([], "k", lazy.spawn("dm-kill -r"), desc='Kill processes '),
        Key([], "l", lazy.spawn("2c-audio -r"), desc='Swap HDMI / WH-1000XM4 audio'),
        Key([], "q", lazy.spawn("dm-logout -r"), desc='Logout menu'),
    ]),

    # Bare F-keys for VNC / hardware pads (no Super). Super+… binds stay.
    Key([], "F1", lazy.group["1"].toscreen(), desc="Switch to group 1"),
    Key([], "F2", lazy.group["2"].toscreen(), desc="Switch to group 2"),
    Key([], "F3", lazy.group["3"].toscreen(), desc="Switch to group 3"),
    Key([], "F4", lazy.group["4"].toscreen(), desc="Switch to group 4"),
    Key([], "F5", lazy.group["5"].toscreen(), desc="Switch to group 5"),
    # F6, F7, F9 reserved
    Key([], "F8", lazy.window.kill(), desc="Kill focused window"),
    Key([], "F10", lazy.spawn(myTerm), desc="Terminal"),
    Key([], "F11", lazy.spawn("2c-hub -r"), desc="List 2c scripts"),
    Key([], "F12", lazy.spawn("rofi -show drun -show-icons"), desc="Run Launcher"),
]

groups = []
group_names = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]

# Uncomment only one of the following lines
group_labels = ["", "", "👁", "", "", "", "✀", "🗯", "", "⎙"]
#group_labels = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
#group_labels = ["DEV", "WWW", "SYS", "DOC", "VBOX", "CHAT", "MUS", "VID", "GFX", "MISC"]

# The default layout for each of the 10 workspaces. Tile 1 is Max (fullscreen
# pane, no split). The rest stay MonadTall.
group_layouts = ["max", "monadtall", "monadtall", "monadtall", "monadtall", "monadtall", "monadtall", "monadtall", "monadtall", "monadtall"]

# Pin autostart apps: Steam Big Picture, Eden, and PCSX2 -> 1, kitty+grok -> 3.
# Blak: main GUI / room sim / beam profile -> 5; BCP GUI / nozzle screens -> 6.
group_matches = {
    "1": [
        Match(wm_class=re.compile(r"^(steam|steamwebhelper)$", re.I)),
        Match(title=re.compile(r"steam big picture", re.I)),
        Match(wm_class=re.compile(r"^eden$", re.I)),
        Match(wm_class=re.compile(r"^(pcsx2\.appimage|pcsx2-qt)$", re.I)),
    ],
    "3": [
        Match(wm_class="grok-cli"),
    ],
    "5": [
        Match(wm_class=re.compile(r"com[.-]iba[.-]", re.I)),
    ],
}

for i in range(len(group_names)):
    groups.append(
        Group(
            name=group_names[i],
            layout=group_layouts[i].lower(),
            label=group_labels[i],
            matches=group_matches.get(group_names[i], []),
        ))

# BCP Simulators + all-devices stub: keep running, never show in the bar.
groups.append(ScratchPad("hidden", []))

for i in groups:
    if isinstance(i, ScratchPad):
        continue
    keys.extend(
        [
            # mod1 + letter of group = switch to group
            Key(
                [mod],
                i.name,
                lazy.group[i.name].toscreen(),
                desc="Switch to group {}".format(i.name),
            ),
            # mod1 + shift + letter of group = move focused window to group
            Key(
                [mod, "shift"],
                i.name,
                lazy.window.togroup(i.name, switch_group=False),
                desc="Move focused window to group {}".format(i.name),
            ),
        ]
    )

colors = colors.Dracula

layout_theme = {"border_width": 2,
                "margin": 12,
                "border_focus": colors[8],
                "border_normal": colors[0]
                }

layouts = [
    layout.MonadTall(**layout_theme, change_ratio=0.02, change_size=20),
    layout.MonadWide(**layout_theme, change_ratio=0.02, change_size=20),
    layout.Tile(**layout_theme),
    # True fullscreen: no border, no gap. Bar is hidden while this layout is active.
    layout.Max(border_width=0, margin=0, border_focus="#000000", border_normal="#000000"),
    #layout.Bsp(**layout_theme),
    #layout.Floating(**layout_theme)
    #layout.RatioTile(**layout_theme),
    #layout.VerticalTile(**layout_theme),
    #layout.Matrix(**layout_theme),
    #layout.Stack(**layout_theme, num_stacks=2),
    #layout.Columns(**layout_theme),
    #layout.TreeTab(
    #     font = "Ubuntu Bold",
    #     fontsize = 11,
    #     border_width = 0,
    #     bg_color = colors[0],
    #     active_bg = colors[8],
    #     active_fg = colors[2],
    #     inactive_bg = colors[1],
    #     inactive_fg = colors[0],
    #     padding_left = 8,
    #     padding_x = 8,
    #     padding_y = 6,
    #     sections = ["ONE", "TWO", "THREE"],
    #     section_fontsize = 10,
    #     section_fg = colors[7],
    #     section_top = 15,
    #     section_bottom = 15,
    #     level_shift = 8,
    #     vspace = 3,
    #     panel_width = 240
    #     ),
    #layout.Zoomy(**layout_theme),
]

widget_defaults = dict(
    font="Ubuntu Bold",
    fontsize = 12,
    padding = 0,
    background=colors[0]
)

extension_defaults = widget_defaults.copy()

def init_widgets_list():
    widgets_list = [
        widget.Spacer(length = 8),
        widget.Image(
                 filename = "~/.config/qtile/icons/archlinux-logo.png",
                 scale = True,
                 margin = 7,
                 mouse_callbacks = {'Button1': lambda: qtile.spawn("qtilekeys-yad")},
                 ),
        widget.Prompt(
                 font = "Ubuntu Mono",
                 fontsize=14,
                 foreground = colors[1]
        ),
        widget.GroupBox(
                 font = "Ubuntu Mono",
                 fontsize = 18,
                 margin_y = 2,
                 margin_x = 10,
                 padding_y = 0,
                 padding_x = 2,
                 borderwidth = 3,
                 active = colors[8],
                 inactive = colors[9],
                 rounded = False,
                 highlight_color = colors[0],
                 highlight_method = "line",
                 this_current_screen_border = colors[7],
                 this_screen_border = colors [4],
                 other_current_screen_border = colors[7],
                 other_screen_border = colors[4],
                 ),
        widget.TextBox(
                 text = '|',
                 font = "Ubuntu Mono",
                 foreground = colors[9],
                 padding = 2,
                 fontsize = 14
                 ),
        LaunchBar(
                 progs = [
                     ("~/.config/qtile/icons/brave.png", "brave-origin", "Brave"),
                     ("~/.config/qtile/icons/kitty.png", "kitty", "Terminal"),
                     ("~/.config/qtile/icons/thunar.png", "Thunar", "Files"),
                     ("~/.config/qtile/icons/steam.png", "steam-bigpicture", "Steam Big Picture"),
                     ("~/.config/qtile/icons/n64.png", "/home/bb/.local/bin/eden", "Eden"),
                     ("~/.config/qtile/icons/ps.png", "/home/bb/.local/bin/pcsx2", "PCSX2"),
                 ],
                 padding = 8,
                 icon_size = 22,
                 y_nudge = -3,
        ),
        widget.TextBox(
                 text = '|',
                 font = "Ubuntu Mono",
                 foreground = colors[9],
                 padding = 2,
                 fontsize = 14
                 ),
        widget.CurrentLayout(
                 foreground = colors[1],
                 padding = 5
                 ),
        widget.TextBox(
                 text = '|',
                 font = "Ubuntu Mono",
                 foreground = colors[9],
                 padding = 2,
                 fontsize = 14
                 ),
        widget.WindowName(
                 foreground = colors[6],
                 padding = 8,
                 max_chars = 40
                 ),
        widget.GenPollText(
                 update_interval = 300,
                 func = lambda: subprocess.check_output("printf $(uname -r)", shell=True, text=True),
                 foreground = colors[3],
                 padding = 8, 
                 fmt = '❤  {}',
                 ),
        widget.CPU(
                 foreground = colors[4],
                 padding = 8, 
                 mouse_callbacks = {'Button1': lambda: qtile.spawn(myTerm + ' -e htop')},
                 format = '  Cpu: {load_percent:.0f}% {freq_current:.0f}GHz',
                 ),
        HwmonTemps(
                 foreground = colors[6],
                 padding = 8,
                 background = colors[0],
                 foreground_alert = colors[3],
                 threshold = 80,
                 update_interval = 5,
                 format = '🌡  CPU: {temp:.0f}°C',
                 ),
        widget.Memory(
                 foreground = colors[8],
                 padding = 8, 
                 mouse_callbacks = {'Button1': lambda: qtile.spawn(myTerm + ' -e htop')},
                 measure_mem = 'G',
                 format = '{MemUsed:.0f}G',
                 fmt = '🖥  Mem: {}',
                 ),
        widget.DF(
                 update_interval = 60,
                 foreground = colors[5],
                 padding = 8, 
                 mouse_callbacks = {'Button1': lambda: qtile.spawn('notify-disk')},
                 partition = '/mnt/data',
                 measure = 'G',
                 format = '{uf:.0f}G free',
                 fmt = '🖴  Disk: {}',
                 visible_on_warn = False,
                 ),
        widget.Volume(
                 foreground = colors[7],
                 padding = 8,
                 fmt = '🕫  Vol: {}',
                 # PipeWire HDMI, not ALSA Master (that mixer stays at 0%).
                 get_volume_command = "pactl get-sink-volume @DEFAULT_SINK@",
                 check_mute_command = "pactl get-sink-mute @DEFAULT_SINK@",
                 check_mute_string = "yes",
                 volume_up_command = "pactl set-sink-volume @DEFAULT_SINK@ +5%",
                 volume_down_command = "pactl set-sink-volume @DEFAULT_SINK@ -5%",
                 mute_command = "pactl set-sink-mute @DEFAULT_SINK@ toggle",
                 volume_app = "pavucontrol",
                 mouse_callbacks = {'Button1': lambda: qtile.spawn("pavucontrol")},
                 ),
        widget.Clock(
                 foreground = colors[8],
                 padding = 8, 
                 mouse_callbacks = {'Button1': lambda: qtile.spawn('notify-date')},
                 ## Uncomment for date and time 
                 # format = "⧗  %a, %b %d - %H:%M",
                 ## Uncomment for time only
                 format = "⧗  %I:%M %p",
                 ),
        widget.Systray(padding = 6),
        widget.Spacer(length = 8),

        ]
    return widgets_list

def init_widgets_screen1():
    widgets_screen1 = init_widgets_list()
    return widgets_screen1 

# Other monitors get the same bar minus Systray (only one instance is allowed).
def init_widgets_screen2():
    widgets_screen2 = init_widgets_list()
    return [w for w in widgets_screen2 if not isinstance(w, widget.Systray)]

# For adding transparency to your bar, add (background="#00000000") to the "Screen" line(s)
# For ex: Screen(top=bar.Bar(widgets=init_widgets_screen2(), background="#00000000", size=24)),

def init_screens():
    return [Screen(top=bar.Bar(widgets=init_widgets_screen1(), margin=[8, 12, 0, 12], size=30)),
            Screen(top=bar.Bar(widgets=init_widgets_screen2(), margin=[8, 12, 0, 12], size=30)),
            Screen(top=bar.Bar(widgets=init_widgets_screen2(), margin=[8, 12, 0, 12], size=30))]

if __name__ in ["config", "__main__"]:
    screens = init_screens()
    widgets_list = init_widgets_list()
    widgets_screen1 = init_widgets_screen1()
    widgets_screen2 = init_widgets_screen2()

def window_to_prev_group(qtile):
    if qtile.currentWindow is not None:
        i = qtile.groups.index(qtile.currentGroup)
        qtile.currentWindow.togroup(qtile.groups[i - 1].name)

def window_to_next_group(qtile):
    if qtile.currentWindow is not None:
        i = qtile.groups.index(qtile.currentGroup)
        qtile.currentWindow.togroup(qtile.groups[i + 1].name)

def window_to_previous_screen(qtile):
    i = qtile.screens.index(qtile.current_screen)
    if i != 0:
        group = qtile.screens[i - 1].group.name
        qtile.current_window.togroup(group)

def window_to_next_screen(qtile):
    i = qtile.screens.index(qtile.current_screen)
    if i + 1 != len(qtile.screens):
        group = qtile.screens[i + 1].group.name
        qtile.current_window.togroup(group)

def switch_screens(qtile):
    i = qtile.screens.index(qtile.current_screen)
    group = qtile.screens[i - 1].group
    qtile.current_screen.set_group(group)

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", resize_window(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
    # Drag(["mod1"], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    # Drag(["mod1"], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    # Click(["mod1"], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []  # type: list
follow_mouse_focus = True
bring_front_click = False
cursor_warp = False
floating_layout = layout.Floating(
    border_focus=colors[8],
    border_width=2,
    float_rules=[
        # Run the utility of `xprop` to see the wm class and name of an X client.
        *layout.Floating.default_float_rules,
        Match(wm_class="confirmreset"),   # gitk
        Match(wm_class="dialog"),         # dialog boxes
        Match(wm_class="download"),       # downloads
        Match(wm_class="error"),          # error msgs
        Match(wm_class="file_progress"),  # file progress boxes
        Match(wm_class='kdenlive'),       # kdenlive
        Match(wm_class="makebranch"),     # gitk
        Match(wm_class="maketag"),        # gitk
        Match(wm_class="notification"),   # notifications
        Match(wm_class='pinentry-gtk-2'), # GPG key password entry
        Match(wm_class="ssh-askpass"),    # ssh-askpass
        Match(wm_class="gcr-prompter"),   # gnome-keyring unlock
        Match(title=re.compile(r"^unlock login keyring$", re.I)),
        Match(wm_class="toolbar"),        # toolbars
        Match(wm_class="Yad"),            # yad boxes
        Match(title="branchdialog"),      # gitk
        Match(title='Confirmation'),      # tastyworks exit box
        Match(title='Qalculate!'),        # qalculate-gtk
        Match(title="pinentry"),          # GPG key password entry
        Match(title="tastycharts"),       # tastytrade pop-out charts
        Match(title="tastytrade"),        # tastytrade pop-out side gutter
        Match(title="tastytrade - Portfolio Report"), # tastytrade pop-out allocation
        Match(wm_class="tasty.javafx.launcher.LauncherFxApp"), # tastytrade settings
        # Proton/Steam games: keep them floating so fullscreen swapchains
        # are not forced through a tiled ConfigureWindow.
        Match(wm_class=re.compile(r"^steam_app_")),
        Match(wm_class=re.compile(r"^ds2\.exe$", re.I)),
        Match(title=re.compile(r"DEATH STRANDING 2", re.I)),
        # Blak/JavaFX confirmations (Version check failed is TYPE_NORMAL, not a dialog).
        Match(wm_class=re.compile(r"com[.-]iba[.-]", re.I),
              title=re.compile(
                  r"^(version check failed|script engine\b|user option selection|no checksum found\.?|info(rmation)?|warn(ing)?|error|alert|question|confirm(ation)?)\b",
                  re.I,
              )),
    ]
)
auto_fullscreen = True
focus_on_window_activation = "smart"
# Stock reconfigure_screens crashes (and can install a dummy 0x0 Screen with
# no bar) when Steam Gamepad UI fires a RandR event with no usable outputs.
# Handle screen_change ourselves instead.
reconfigure_screens = False

# If things like steam games want to auto-minimize themselves when losing
# focus, should we respect this or not?
# False: a Steam overlay / PSN WebView2 popup must not minimize the game.
auto_minimize = False

@hook.subscribe.startup_once
def start_once():
    home = os.path.expanduser('~')
    subprocess.call([home + '/.config/qtile/autostart.sh'])


def _wm_classes(window):
    return [str(c).lower() for c in (window.get_wm_class() or [])]


def _is_proton_game(window):
    classes = _wm_classes(window)
    joined = " ".join(classes)
    title = (window.name or "").lower()
    return (
        "steam_app_" in joined
        or any(c.endswith(".exe") for c in classes)
        or "death stranding 2" in title
    )


def _is_steam_bigpicture_window(window):
    """Main Steam / Big Picture window, not games, tray icons, or menus."""
    if _is_proton_game(window):
        return False
    classes = _wm_classes(window)
    if "steam" not in " ".join(classes):
        return False
    wtype = str(window.get_wm_type() or "normal").lower()
    if wtype not in ("normal",):
        return False
    title = (window.name or "").strip().lower()
    if title not in ("steam", "steam big picture mode") and "big picture" not in title:
        return False
    try:
        width, height = window.get_size()
    except Exception:
        width = height = 0
    # Helper/tray surfaces are tiny; Big Picture fills the screen.
    if width and height and (width < 400 or height < 300):
        return False
    return True


def _is_eden_library_window(window):
    """Eden's library UI only ('Eden Eden | …'). Never the game render window."""
    if "eden" not in _wm_classes(window):
        return False
    wtype = str(window.get_wm_type() or "normal").lower()
    if wtype not in ("normal",):
        return False
    title = (window.name or "").strip().lower()
    if not title:
        return False
    # Library: "Eden Eden | …" or the pre-load title "eden 0.2.1 master".
    # Game windows are "eden 0.2.1 master | <title> | …"
    if not (title.startswith("eden eden") or " | " not in title):
        return False
    try:
        width, height = window.get_size()
    except Exception:
        width = height = 0
    if width and height and (width < 400 or height < 300):
        return False
    return True


def _fullscreen_steam_ui(window):
    if not (_is_steam_bigpicture_window(window) or _is_eden_library_window(window)):
        return
    if not window.fullscreen:
        window.fullscreen = True


# gcr-prompter is a normal window, not a dialog. A focused fullscreen window
# (Steam on the Max layout) stacks above _NET_WM_STATE_ABOVE, and picom then
# unredirects that fullscreen window, so the prompt is invisible and clicks
# and keys never reach it.
_PROMPT_CLASSES = {
    "gcr-prompter",
    "gcr-prompt",
    "pinentry",
    "pinentry-gtk",
    "pinentry-gtk-2",
    "pinentry-gnome3",
    "ssh-askpass",
    "ksshaskpass",
}
_prompt_busy = False
_prompt_reclaim = False


def _is_secret_prompt(window):
    try:
        classes = set(_wm_classes(window))
        title = (window.name or "").strip().lower()
        width, height = window.get_size()
    except Exception:
        return False
    # The prompter also maps a 10x10 helper. Only the real dialog.
    if width < 80 or height < 40:
        return False
    if classes & _PROMPT_CLASSES:
        return True
    if "polkit" in " ".join(classes) and "auth" in title:
        return True
    return title.startswith("unlock ") and "keyring" in title


def _present_secret_prompt(window):
    """Float, focus, and raise a password prompt over a fullscreen window."""
    global _prompt_busy
    if _prompt_busy or not _is_secret_prompt(window):
        return
    if getattr(window, "minimized", False):
        return
    _prompt_busy = True
    try:
        if not window.floating:
            window.floating = True
        try:
            window.keep_above(True)
        except Exception:
            logger.exception("prompt keep_above")
        group = getattr(window, "group", None)
        if group is not None and group.screen is None:
            try:
                group.toscreen()
            except Exception:
                logger.exception("prompt toscreen")
        if group is not None and group.current_window is not window:
            try:
                group.focus(window, warp=False)
            except Exception:
                logger.exception("prompt focus")
        try:
            window.bring_to_front()
        except Exception:
            logger.exception("prompt raise")
        try:
            window._ungrab_click()
        except Exception:
            pass
    finally:
        _prompt_busy = False


def _visible_secret_prompt():
    try:
        windows = list(qtile.windows_map.values())
    except Exception:
        return None
    for window in windows:
        if not _is_secret_prompt(window):
            continue
        group = getattr(window, "group", None)
        if group is not None and group.screen is not None:
            return window
    return None


def _raise_visible_prompts():
    prompt = _visible_secret_prompt()
    if prompt is not None:
        _present_secret_prompt(prompt)


def _dedupe_group_layout(group):
    """Drop duplicate tiled clients. group.add() has no guard, so a window
    can occupy two MonadTall slots: one real pane and one empty ghost."""
    if group is None:
        return
    changed = False
    for layout in getattr(group, "layouts", []):
        clients_obj = getattr(layout, "clients", None)
        clients = getattr(clients_obj, "clients", None)
        if not clients:
            continue
        seen = set()
        unique = []
        for client in clients:
            key = id(client)
            if key in seen:
                continue
            seen.add(key)
            unique.append(client)
        if len(unique) != len(clients):
            clients[:] = unique
            if hasattr(layout, "do_normalize"):
                layout.do_normalize = True
            changed = True
    if changed:
        try:
            group.layout_all()
        except Exception:
            logger.exception("failed to relayout after dropping duplicate tiles")


_BLAK_POPUP_TITLE = re.compile(
    r"^(version check failed|info(rmation)?|warn(ing)?|error|alert|question|confirm(ation)?)\b",
    re.I,
)


def _is_blak_window(window):
    return any("iba" in c and ("blak" in c or "icomp" in c) for c in _wm_classes(window))


def _is_blak_popup(window):
    if not _is_blak_window(window):
        return False
    wtype = str(window.get_wm_type() or "").lower()
    if wtype in ("dialog", "utility", "splash", "notification"):
        return True
    return bool(_BLAK_POPUP_TITLE.match((window.name or "").strip()))


def _float_blak_popups(window):
    if _is_blak_popup(window) and not window.floating:
        window.floating = True


_BLAK_BACKGROUND_TITLE = re.compile(
    r"^(bcp simulators|all devices stub\b.*)$",
    re.I,
)
_BLAK_GROUP6_TITLE = re.compile(
    r"^(bcp gui|cgtr nozzle service screens)\b",
    re.I,
)


def _is_blak_background_window(window):
    if not _is_blak_window(window):
        return False
    return bool(_BLAK_BACKGROUND_TITLE.match((window.name or "").strip()))


def _blak_pin_group(window):
    """Workspace 5 = Blak + room sim + beam profile; 6 = BCP GUI + nozzle."""
    if not _is_blak_window(window):
        return None
    if _is_blak_popup(window):
        return "5"
    if _is_blak_background_window(window):
        return "hidden"
    title = (window.name or "").strip()
    if not title or title.lower() in ("loading", "loading..."):
        return None
    if _BLAK_GROUP6_TITLE.match(title):
        return "6"
    return "5"


def _hide_blak_background(window):
    """BCP simulators and device stubs stay running but off-screen."""
    if not _is_blak_background_window(window):
        return
    try:
        if not window.minimized:
            window.minimized = True
    except Exception:
        pass
    current = getattr(getattr(window, "group", None), "name", None)
    if current != "hidden":
        try:
            window.togroup("hidden")
        except Exception:
            pass


def _pin_autostart_windows(window):
    """Steam/Eden on 1, grok on 3, Blak 5/6/hidden by window title."""
    classes = _wm_classes(window)
    if "grok-cli" in classes:
        target = "3"
    elif _is_eden_library_window(window):
        target = "1"
    elif _is_steam_bigpicture_window(window):
        target = "1"
    elif _is_blak_window(window):
        target = _blak_pin_group(window)
        if target is None:
            return
        if target == "hidden":
            _hide_blak_background(window)
            return
    else:
        return
    current = getattr(getattr(window, "group", None), "name", None)
    if current != target:
        try:
            window.togroup(target)
        except Exception:
            pass
    _dedupe_group_layout(getattr(window, "group", None))


@hook.subscribe.client_new
def float_proton_games(window):
    if _is_proton_game(window):
        window.floating = True
        return
    # Do not togroup() here. Group.matches already sends steam/eden/pcsx2 -> 1,
    # grok-cli -> 3, blak class -> 5. Title-based 6/hidden happens in
    # managed/name_updated. togroup during client_new duplicates tiles.
    _fullscreen_steam_ui(window)
    _float_blak_popups(window)
    _present_secret_prompt(window)
    try:
        qtile.call_later(0.3, lambda: _present_secret_prompt(window))
        qtile.call_later(0.8, lambda: _fullscreen_steam_ui(window))
        qtile.call_later(0.8, lambda: _pin_autostart_windows(window))
        qtile.call_later(0.8, lambda: _float_blak_popups(window))
        qtile.call_later(0.8, lambda: _hide_blak_background(window))
        qtile.call_later(0.9, lambda: _present_secret_prompt(window))
    except Exception:
        pass


@hook.subscribe.client_managed
def steam_ui_managed(window):
    _pin_autostart_windows(window)
    _fullscreen_steam_ui(window)
    _float_blak_popups(window)
    _hide_blak_background(window)
    _drop_chromium_size_inc(window)
    _present_secret_prompt(window)


def _drop_chromium_size_inc(window):
    cls = " ".join(_wm_classes(window))
    if not re.search(r"brave|chrom|vivaldi|microsoft-edge", cls, re.I):
        return
    _drop_size_increments(window)
    _clear_fake_maximized(window)


@hook.subscribe.client_name_updated
def steam_ui_renamed(window):
    _pin_autostart_windows(window)
    _fullscreen_steam_ui(window)
    _float_blak_popups(window)
    _hide_blak_background(window)
    _present_secret_prompt(window)


@hook.subscribe.client_focus
def _prompt_keep_focus(window):
    """A password prompt keeps focus while it is on screen.

    Focused fullscreen Steam outranks _NET_WM_STATE_ABOVE. Returning focus
    here is what makes the prompt clickable.
    """
    global _prompt_reclaim
    prompt = _visible_secret_prompt()
    if prompt is None or prompt is window or _prompt_reclaim or _prompt_busy:
        return
    _prompt_reclaim = True

    def _reclaim(prompt=prompt):
        global _prompt_reclaim
        _prompt_reclaim = False
        if getattr(prompt, "group", None) is None:
            return
        _present_secret_prompt(prompt)

    try:
        qtile.call_later(0.05, _reclaim)
    except Exception:
        _prompt_reclaim = False


def _sync_bar_for_max_layout(*_args):
    """Keep the bar mapped. On Max, tiled windows go fullscreen over it."""
    try:
        groups = qtile.groups
        screens = qtile.screens
    except Exception:
        return
    for screen in screens:
        bar = getattr(screen, "top", None)
        if bar is None:
            continue
        try:
            bar.show(True)
        except Exception:
            pass
    # Fullscreen counts as floating, so those windows are still updated here.
    # Otherwise Max sticks after the layout switches back to MonadTall.
    cleared = []
    for group in groups:
        on_max = getattr(group.layout, "name", "") == "max"
        for win in list(getattr(group, "windows", []) or []):
            if getattr(win, "minimized", False):
                continue
            if getattr(win, "floating", False) and not getattr(win, "fullscreen", False):
                continue
            want_fs = on_max
            try:
                is_fs = bool(getattr(win, "fullscreen", False))
                if is_fs != want_fs:
                    win.fullscreen = want_fs
                if is_fs and not want_fs:
                    cleared.append(win)
            except Exception:
                logger.exception("sync max fullscreen")
    if not cleared:
        return

    def _settle(wins=tuple(cleared)):
        for win in wins:
            if getattr(win, "floating", False) or getattr(win, "fullscreen", False):
                continue
            _kick_window_size(win)

    try:
        qtile.call_later(0.05, _settle)
    except Exception:
        _settle()


@hook.subscribe.layout_change
def _bar_on_layout_change(layout, group):
    _sync_bar_for_max_layout()


@hook.subscribe.setgroup
def _bar_on_group_change():
    _sync_bar_for_max_layout()


@hook.subscribe.client_killed
def _bar_on_client_killed(window):
    _sync_bar_for_max_layout()


@hook.subscribe.client_managed
def _bar_on_client_managed(window):
    _sync_bar_for_max_layout()


@hook.subscribe.startup
def _heal_ghost_tiles():
    for group in qtile.groups:
        _dedupe_group_layout(group)
    _sync_bar_for_max_layout()
    _raise_visible_prompts()


@hook.subscribe.screen_change
def _safe_reconfigure_screens(*_args):
    """Ignore empty/bogus RandR events; recover if the screen was zeroed."""
    try:
        outputs = qtile.get_output_info()
    except Exception:
        logger.exception("screen_change: get_output_info failed")
        return
    usable = [o for o in outputs if o.rect.width > 0 and o.rect.height > 0]
    if not usable:
        logger.warning("screen_change ignored: no usable outputs")
        return

    current = [
        (getattr(s, "x", 0), getattr(s, "y", 0), getattr(s, "width", 0), getattr(s, "height", 0))
        for s in qtile.screens
    ]
    incoming = [(o.rect.x, o.rect.y, o.rect.width, o.rect.height) for o in usable]
    broken = (not qtile.screens) or any(
        (not hasattr(s, "group")) or s.width == 0 or s.height == 0 for s in qtile.screens
    )
    if current == incoming and not broken:
        return

    # Dummy Screen() objects have no .group; stock reconfigure_screens crashes.
    fallback = None
    if qtile.groups:
        fallback = getattr(qtile, "current_group", None) or qtile.groups[0]
    for s in qtile.screens:
        if not hasattr(s, "group") and fallback is not None:
            s.group = fallback
    try:
        qtile.reconfigure_screens()
    except Exception:
        logger.exception("screen_change: reconfigure_screens failed")

# XXX: Gasp! We're lying here. In fact, nobody really uses or cares about this
# string besides java UI toolkits; you can see several discussions on the
# mailing lists, GitHub issues, and other WM documentation that suggest setting
# this string if your java app doesn't work correctly. We may as well just lie
# and say that we're a working one by default.
#
# We choose LG3D to maximize irony: it is a 3D non-reparenting WM written in
# java that happens to be on java's whitelist.
wmname = "LG3D"
