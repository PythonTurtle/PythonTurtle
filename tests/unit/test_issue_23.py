"""
Regression test for issue #23 (splitter double-click unsplitting one half).
"""
import contextlib
import importlib
import queue
import sys
import types


@contextlib.contextmanager
def _isolated_modules(*mod_names):
    saved = {
        name: sys.modules.pop(name)
        for name in mod_names
        if name in sys.modules
    }
    try:
        yield
    finally:
        for name in mod_names:
            sys.modules.pop(name, None)
            parent_name, _, attr = name.rpartition(".")
            parent = sys.modules.get(parent_name)
            if parent is not None and hasattr(parent, attr):
                delattr(parent, attr)
        for name, mod in saved.items():
            sys.modules[name] = mod
            parent_name, _, attr = name.rpartition(".")
            parent = sys.modules.get(parent_name)
            if parent is not None:
                setattr(parent, attr, mod)


def _install_wx_splitter_stub(monkeypatch):
    """Install a wx stub modeling wx.SplitterWindow double-click unsplit."""
    pkg_res_mod = types.ModuleType("pkg_resources")
    pkg_res_mod.resource_filename = lambda pkg, path: path
    pkg_res_mod.resource_string = lambda pkg, path: b"line1\nline2"
    monkeypatch.setitem(sys.modules, "pkg_resources", pkg_res_mod)

    wx_mod = types.ModuleType("wx")
    wx_mod.SP_LIVE_UPDATE = 0x0080
    wx_mod.EVT_SPLITTER_DCLICK = object()
    wx_mod.EVT_BUTTON = object()
    wx_mod.EVT_MENU = object()
    wx_mod.EVT_SET_FOCUS = object()
    wx_mod.EVT_CHILD_FOCUS = object()
    wx_mod.EVT_KEY_DOWN = object()
    wx_mod.EVT_PAINT = object()
    wx_mod.EVT_SIZE = object()
    wx_mod.EVT_IDLE = object()
    wx_mod.EVT_CHAR = object()
    wx_mod.EVT_CONTEXT_MENU = object()
    wx_mod.EVT_UPDATE_UI = object()
    wx_mod.EVT_WINDOW_DESTROY = object()
    wx_mod.SUNKEN_BORDER = 0
    wx_mod.CLIP_CHILDREN = 0
    wx_mod.DEFAULT_FRAME_STYLE = 0
    wx_mod.DefaultPosition = (-1, -1)
    wx_mod.DefaultSize = (-1, -1)
    wx_mod.BITMAP_TYPE_ICO = 1
    wx_mod.VERTICAL = 1
    wx_mod.HORIZONTAL = 2
    wx_mod.EXPAND = 4
    wx_mod.ALL = 8
    wx_mod.ITEM_CHECK = 1
    wx_mod.WXK_HOME = 1
    wx_mod.WXK_NUMPAD_HOME = 2
    wx_mod.WXK_END = 3
    wx_mod.WXK_NUMPAD_END = 4
    wx_mod.WXK_LEFT = 5
    wx_mod.WXK_RIGHT = 6
    wx_mod.WXK_UP = 7
    wx_mod.WXK_DOWN = 8
    wx_mod.WXK_PAGEUP = 9
    wx_mod.WXK_PAGEDOWN = 10
    wx_mod.ID_CUT = 5031
    wx_mod.ID_COPY = 5032
    wx_mod.ID_PASTE = 5033
    wx_mod.ID_SELECTALL = 5034
    wx_mod.ID_CLEAR = 5035
    wx_mod.ID_UNDO = 5036
    wx_mod.ID_REDO = 5037
    wx_mod.SOLID = 1
    wx_mod.TRANSPARENT = 0

    class _BaseWindow:
        def __init__(self, *args, **kwargs):
            self._handlers = {}

        def Bind(self, event, handler, source=None, id=-1):
            self._handlers[event] = handler

        def SetSizer(self, sizer):
            pass

        def SetFocus(self):
            pass

        def Layout(self):
            pass

        def GetSize(self):
            return (600, 600)

        def GetVirtualSize(self):
            return (600, 600)

        def SetVirtualSize(self, size):
            pass

        def Refresh(self):
            pass

    class Frame(_BaseWindow):
        def SetDoubleBuffered(self, val):
            pass

        def SetIcon(self, icon):
            pass

        def SetMenuBar(self, bar):
            pass

        def Centre(self):
            pass

        def Maximize(self):
            pass

        def Show(self):
            pass

    class Panel(_BaseWindow):
        pass

    class SplitterWindow(_BaseWindow):
        def __init__(self, parent, style=0):
            super().__init__(parent)
            self.minimum_pane_size = 0
            self.is_split = False
            self.sash_position = 0
            self.sash_gravity = 0.0

        def SplitHorizontally(self, win1, win2, sashPosition=0):
            self.is_split = True
            self.sash_position = sashPosition

        def SetSashGravity(self, gravity):
            self.sash_gravity = gravity

        def SetSashPosition(self, position):
            self.sash_position = position

        def SetMinimumPaneSize(self, min_pane_size):
            self.minimum_pane_size = min_pane_size

        def simulate_double_click(self):
            vetoed = False

            def veto():
                nonlocal vetoed
                vetoed = True

            evt = types.SimpleNamespace(Veto=veto)
            handler = self._handlers.get(wx_mod.EVT_SPLITTER_DCLICK)
            if handler is not None:
                handler(evt)
            if not vetoed and self.minimum_pane_size == 0:
                self.is_split = False

    class BoxSizer:
        def __init__(self, orient):
            pass

        def Add(self, *args, **kwargs):
            pass

        def Show(self, *args, **kwargs):
            pass

        def Hide(self, *args, **kwargs):
            pass

        def Layout(self):
            pass

    class MenuBar:
        def Append(self, menu, title):
            pass

    class Menu:
        def Append(self, item):
            pass

        def AppendSeparator(self):
            pass

    class MenuItem:
        def __init__(self, *args, **kwargs):
            pass

        def Check(self, state=True):
            pass

    class StaticBitmap:
        def __init__(self, *args, **kwargs):
            pass

        def GetSize(self):
            return (100, 100)

    wx_mod.Frame = Frame
    wx_mod.Panel = Panel
    wx_mod.SplitterWindow = SplitterWindow
    wx_mod.BoxSizer = BoxSizer
    wx_mod.MenuBar = MenuBar
    wx_mod.Menu = Menu
    wx_mod.MenuItem = MenuItem
    wx_mod.StaticBitmap = StaticBitmap
    wx_mod.Icon = lambda *a, **kw: object()
    wx_mod.Bitmap = lambda *a, **kw: object()
    wx_mod.Colour = lambda *a, **kw: object()
    wx_mod.CallLater = lambda *a, **kw: None
    wx_mod.CallAfter = lambda *a, **kw: None
    wx_mod.BusyCursor = lambda: None

    adv_mod = types.ModuleType("wx.adv")
    adv_mod.AboutDialogInfo = lambda: types.SimpleNamespace(
        SetDescription=lambda *a: None,
        SetLicence=lambda *a: None,
        SetCopyright=lambda *a: None,
        SetName=lambda *a: None,
        SetVersion=lambda *a: None,
        SetWebSite=lambda *a: None,
        SetDevelopers=lambda *a: None,
        SetIcon=lambda *a: None,
    )
    adv_mod.AboutBox = lambda *a, **kw: None

    aui_mod = types.ModuleType("wx.aui")
    aui_mod.AUI_NB_TOP = 0

    class AuiNotebook(_BaseWindow):
        def AddPage(self, page, caption=""):
            pass

    aui_mod.AuiNotebook = AuiNotebook

    lib_mod = types.ModuleType("wx.lib")
    buttons_mod = types.ModuleType("wx.lib.buttons")
    buttons_mod.GenBitmapButton = lambda *a, **kw: _BaseWindow()
    scrolled_mod = types.ModuleType("wx.lib.scrolledpanel")

    class ScrolledPanel(_BaseWindow):
        def SetupScrolling(self):
            pass

        def Scroll(self, x, y):
            pass

    scrolled_mod.ScrolledPanel = ScrolledPanel

    stc_mod = types.ModuleType("wx.stc")
    stc_mod.STC_MARK_ROUNDRECT = 0

    py_mod = types.ModuleType("wx.py")
    buf_mod = types.ModuleType("wx.py.buffer")
    buf_mod.Buffer = lambda: object()
    disp_mod = types.ModuleType("wx.py.dispatcher")
    disp_mod.send = lambda *a, **kw: None

    class EditWindow(_BaseWindow):
        def __init__(self, parent, id=-1, pos=None, size=None, style=0):
            super().__init__(parent)

        def wrap(self):
            pass

        def MarkerDefine(self, *args):
            pass

        def GetCurrentPos(self):
            return 0

        def GetTextLength(self):
            return 0

        def GetCurLine(self):
            return ("", 0)

        def AddText(self, text):
            pass

        def EnsureCaretVisible(self):
            pass

        def EmptyUndoBuffer(self):
            pass

        def ScrollToColumn(self, col):
            pass

        def ScrollToLine(self, line):
            pass

    editwindow_mod = types.ModuleType("wx.py.editwindow")
    editwindow_mod.EditWindow = EditWindow
    frame_mod = types.ModuleType("wx.py.frame")
    frame_mod.Frame = type("Frame", (), {})
    frame_mod.ShellFrameMixin = type("ShellFrameMixin", (), {})
    frame_mod.ID_COPY_PLUS = 9001
    frame_mod.ID_PASTE_PLUS = 9002
    pseudo_mod = types.ModuleType("wx.py.pseudo")
    pseudo_mod.PseudoFileIn = lambda *a, **kw: types.SimpleNamespace(
        input="", isreading=False
    )
    pseudo_mod.PseudoFileOut = lambda *a, **kw: object()
    pseudo_mod.PseudoFileErr = lambda *a, **kw: object()
    interp_mod = types.ModuleType("wx.py.interpreter")

    class Interpreter:
        def __init__(self, locals=None, *args, **kwargs):
            self.locals = {} if locals is None else locals
            self.introText = ""

        def getAutoCompleteKeys(self):
            return []

    interp_mod.Interpreter = Interpreter
    version_mod = types.ModuleType("wx.py.version")
    version_mod.VERSION = "0.9"

    wx_mod.adv = adv_mod
    wx_mod.aui = aui_mod
    lib_mod.buttons = buttons_mod
    lib_mod.scrolledpanel = scrolled_mod
    wx_mod.lib = lib_mod
    wx_mod.stc = stc_mod
    wx_mod.py = py_mod

    monkeypatch.setitem(sys.modules, "wx", wx_mod)
    monkeypatch.setitem(sys.modules, "wx.adv", adv_mod)
    monkeypatch.setitem(sys.modules, "wx.aui", aui_mod)
    monkeypatch.setitem(sys.modules, "wx.lib", lib_mod)
    monkeypatch.setitem(sys.modules, "wx.lib.buttons", buttons_mod)
    monkeypatch.setitem(sys.modules, "wx.lib.scrolledpanel", scrolled_mod)
    monkeypatch.setitem(sys.modules, "wx.stc", stc_mod)
    monkeypatch.setitem(sys.modules, "wx.py", py_mod)
    monkeypatch.setitem(sys.modules, "wx.py.buffer", buf_mod)
    monkeypatch.setitem(sys.modules, "wx.py.dispatcher", disp_mod)
    monkeypatch.setitem(sys.modules, "wx.py.editwindow", editwindow_mod)
    monkeypatch.setitem(sys.modules, "wx.py.frame", frame_mod)
    monkeypatch.setitem(sys.modules, "wx.py.pseudo", pseudo_mod)
    monkeypatch.setitem(sys.modules, "wx.py.interpreter", interp_mod)
    monkeypatch.setitem(sys.modules, "wx.py.version", version_mod)


def test_splitter_double_click_does_not_unsplit(monkeypatch):
    _install_wx_splitter_stub(monkeypatch)
    monkeypatch.setattr(sys, "ps1", ">>> ", raising=False)
    monkeypatch.setattr(sys, "ps2", "... ", raising=False)

    with _isolated_modules(
        "pythonturtle.misc.helpers",
        "pythonturtle.my_turtle",
        "pythonturtle.helppages",
        "pythonturtle.turtleprocess",
        "pythonturtle.turtlewidget",
        "pythonturtle.shelltoprocess",
        "pythonturtle.shelltoprocess.shell",
        "pythonturtle.shelltoprocess.forkedpyshell",
        "pythonturtle.application",
    ):
        turtleprocess = importlib.import_module("pythonturtle.turtleprocess")

        class DummyTurtleProcess:
            def __init__(self):
                self.turtle_queue = queue.Queue()
                self.queue_pack = [queue.Queue() for _ in range(4)]
                # Shell.__init__ executes startup script push('') which reads
                # runsource_return_queue.
                self.queue_pack[3].put(False)

            def start(self):
                pass

        monkeypatch.setattr(
            turtleprocess, "TurtleProcess", DummyTurtleProcess
        )

        application = importlib.import_module("pythonturtle.application")
        window = application.ApplicationWindow(None, -1, "PythonTurtle")

        assert window.splitter.minimum_pane_size > 0
        window.splitter.simulate_double_click()
        assert window.splitter.is_split is True
