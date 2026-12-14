"""
Regression tests for issue #131 (RuntimeError on exit when widget is deleted).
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


def _install_wx_lifecycle_stub(monkeypatch):
    """Install a wx stub that simulates C++ deletion on window destroy."""
    pkg_res_mod = types.ModuleType("pkg_resources")
    pkg_res_mod.resource_filename = lambda pkg, path: path
    pkg_res_mod.resource_string = lambda pkg, path: b""
    monkeypatch.setitem(sys.modules, "pkg_resources", pkg_res_mod)

    wx_mod = types.ModuleType("wx")
    wx_mod.SUNKEN_BORDER = 0
    wx_mod.EVT_PAINT = object()
    wx_mod.EVT_SIZE = object()
    wx_mod.EVT_IDLE = object()
    wx_mod.EVT_CHAR = object()
    wx_mod.EVT_KEY_DOWN = object()
    wx_mod.EVT_CONTEXT_MENU = object()
    wx_mod.EVT_UPDATE_UI = object()
    wx_mod.EVT_MENU = object()
    wx_mod.EVT_WINDOW_DESTROY = object()
    wx_mod.CLIP_CHILDREN = 0
    wx_mod.DEFAULT_FRAME_STYLE = 0
    wx_mod.DefaultPosition = (-1, -1)
    wx_mod.DefaultSize = (-1, -1)
    wx_mod.SOLID = 1
    wx_mod.TRANSPARENT = 0
    wx_mod.WXK_END = 1
    wx_mod.WXK_LEFT = 2
    wx_mod.WXK_RIGHT = 3
    wx_mod.WXK_UP = 4
    wx_mod.WXK_DOWN = 5
    wx_mod.WXK_PAGEUP = 6
    wx_mod.WXK_PAGEDOWN = 7
    wx_mod.ID_CUT = 5031
    wx_mod.ID_COPY = 5032
    wx_mod.ID_PASTE = 5033
    wx_mod.ID_SELECTALL = 5034
    wx_mod.ID_CLEAR = 5035
    wx_mod.ID_UNDO = 5036
    wx_mod.ID_REDO = 5037
    wx_mod.wxEVT_IDLE = 100

    scheduled_timers = []

    class FakeCallLater:
        def __init__(self, delay, fn):
            self.delay = delay
            self.fn = fn
            self.stopped = False
            scheduled_timers.append(self)

        def Stop(self):
            self.stopped = True

        def fire(self):
            if not self.stopped:
                self.fn()

    class Panel:
        def __init__(self, parent, *args, **kwargs):
            self._alive = True
            self._handlers = {}

        def __bool__(self):
            return self._alive

        def Bind(self, event, handler, source=None, id=-1):
            self._handlers[event] = handler

        def Destroy(self):
            handler = self._handlers.get(wx_mod.EVT_WINDOW_DESTROY)
            if handler is not None:
                evt = types.SimpleNamespace(
                    Skip=lambda: None,
                    GetEventObject=lambda: self,
                )
                handler(evt)
            self._alive = False

        def Refresh(self):
            if not self._alive:
                raise RuntimeError(
                    "wrapped C/C++ object of type "
                    f"{type(self).__name__} has been deleted"
                )

    def PostEvent(target, event):
        if not target:
            raise RuntimeError(
                "wrapped C/C++ object of type "
                f"{type(target).__name__} has been deleted"
            )

    wx_mod.Colour = lambda *a: None
    wx_mod.Bitmap = lambda *a: None
    wx_mod.Panel = Panel
    wx_mod.CallLater = FakeCallLater
    wx_mod.CallAfter = lambda fn, *a, **kw: None
    wx_mod.PostEvent = PostEvent
    wx_mod.PyEvent = lambda: types.SimpleNamespace(SetEventType=lambda t: None)

    stc_mod = types.ModuleType("wx.stc")
    stc_mod.STC_MARK_ROUNDRECT = 0

    py_mod = types.ModuleType("wx.py")
    buf_mod = types.ModuleType("wx.py.buffer")
    buf_mod.Buffer = lambda: object()
    disp_mod = types.ModuleType("wx.py.dispatcher")
    disp_mod.send = lambda *a, **kw: None

    class EditWindow(Panel):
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

    monkeypatch.setitem(sys.modules, "wx", wx_mod)
    monkeypatch.setitem(sys.modules, "wx.stc", stc_mod)
    monkeypatch.setitem(sys.modules, "wx.py", py_mod)
    monkeypatch.setitem(sys.modules, "wx.py.buffer", buf_mod)
    monkeypatch.setitem(sys.modules, "wx.py.dispatcher", disp_mod)
    monkeypatch.setitem(sys.modules, "wx.py.editwindow", editwindow_mod)
    monkeypatch.setitem(sys.modules, "wx.py.frame", frame_mod)
    monkeypatch.setitem(sys.modules, "wx.py.pseudo", pseudo_mod)
    monkeypatch.setitem(sys.modules, "wx.py.interpreter", interp_mod)
    monkeypatch.setitem(sys.modules, "wx.py.version", version_mod)

    return scheduled_timers


def test_turtlewidget_idle_timer_after_destroy_does_not_raise(monkeypatch):
    scheduled_timers = _install_wx_lifecycle_stub(monkeypatch)
    with _isolated_modules(
        "pythonturtle.misc.helpers",
        "pythonturtle.my_turtle",
        "pythonturtle.turtlewidget",
    ):
        turtlewidget = importlib.import_module("pythonturtle.turtlewidget")
        widget = turtlewidget.TurtleWidget(None, queue.Queue())
        widget.on_idle()
        assert len(scheduled_timers) == 1

        # Child window destroy bubbling up must not stop the parent timer.
        child_evt = types.SimpleNamespace(
            Skip=lambda: None,
            GetEventObject=lambda: object(),
        )
        widget.on_destroy(child_evt)
        assert not scheduled_timers[0].stopped

        widget.Destroy()
        # Even if a timer fires after C++ deletion, no RuntimeError.
        scheduled_timers[0].fn()
        assert scheduled_timers[0].stopped


def test_shell_idle_timer_after_destroy_does_not_raise(monkeypatch):
    scheduled_timers = _install_wx_lifecycle_stub(monkeypatch)
    monkeypatch.setattr(sys, "ps1", ">>> ", raising=False)
    monkeypatch.setattr(sys, "ps2", "... ", raising=False)
    with _isolated_modules(
        "pythonturtle.misc.helpers",
        "pythonturtle.shelltoprocess.forkedpyshell",
    ):
        forkedpyshell = importlib.import_module(
            "pythonturtle.shelltoprocess.forkedpyshell"
        )
        shell = forkedpyshell.Shell(None, locals={}, execStartupScript=False)
        evt = types.SimpleNamespace(Skip=lambda: None)
        shell.OnIdle(evt)
        assert len(scheduled_timers) == 1

        child_evt = types.SimpleNamespace(
            Skip=lambda: None,
            GetEventObject=lambda: object(),
        )
        shell._on_destroy(child_evt)
        assert not scheduled_timers[0].stopped

        shell.Destroy()
        scheduled_timers[0].fn()
        assert scheduled_timers[0].stopped
