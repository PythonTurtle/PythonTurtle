"""
Regression tests for issue #161 (Python 3.10+ and wxPython compatibility).
"""
import contextlib
import importlib
import queue
import sys
import types
import warnings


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


class _WindowIDRef:
    """Minimal stand-in for wx.WindowIDRef on wxPython 4.0.7+."""

    def __init__(self, value):
        self._value = value

    def __int__(self):
        return self._value


def _install_strict_wx_stub(monkeypatch):
    """Install a strict wx stub rejecting float coords and WindowIDRef."""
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

    class Colour:
        def __init__(self, *args):
            self.args = args

    class Point:
        def __init__(self, x, y):
            if not isinstance(x, int) or not isinstance(y, int):
                raise TypeError(
                    "Point(): argument has unexpected type 'float'"
                )
            self.x = x
            self.y = y

    class Image:
        def __init__(self, width=32, height=32):
            self._w = width
            self._h = height

        def GetWidth(self):
            return self._w

        def GetHeight(self):
            return self._h

        def GetSize(self):
            return (self._w, self._h)

        def Rotate(self, angle, centre, interpolating=True):
            if not isinstance(centre, Point):
                raise TypeError("Rotate(): expected wx.Point")
            return self

        def ConvertToBitmap(self):
            return Bitmap(self._w, self._h)

    class Bitmap:
        def __init__(self, *args):
            self.args = args

        def ConvertToImage(self):
            return Image(33, 33)

    class Brush:
        def __init__(self, *args):
            pass

    class Pen:
        def __init__(self, *args):
            pass

    class _BaseDC:
        def SetPen(self, pen):
            pass

        def SetBackground(self, brush):
            pass

        def Clear(self):
            pass

        def DrawLine(self, *args):
            if len(args) == 2:
                for pt in args:
                    if isinstance(pt, Point):
                        continue
                    if not (
                        isinstance(pt, (tuple, list))
                        and len(pt) == 2
                        and all(isinstance(v, int) for v in pt)
                    ):
                        raise TypeError(
                            "DC.DrawLine(): unexpected non-int coordinate"
                        )
            elif len(args) == 4:
                if not all(isinstance(v, int) for v in args):
                    raise TypeError(
                        "DC.DrawLine(): arguments must be int"
                    )
            else:
                raise TypeError("DC.DrawLine(): invalid argument count")

        def DrawBitmap(self, bitmap, *args, **kwargs):
            if len(args) == 1:
                pt = args[0]
                if not isinstance(pt, Point) and not (
                    isinstance(pt, (tuple, list))
                    and len(pt) == 2
                    and all(isinstance(v, int) for v in pt)
                ):
                    raise TypeError(
                        "DC.DrawBitmap(): argument 2 has unexpected type"
                    )
            elif len(args) == 2:
                x, y = args
                if not isinstance(x, int) or not isinstance(y, int):
                    raise TypeError(
                        "DC.DrawBitmap(): unexpected type 'float'"
                    )
            else:
                raise TypeError("DC.DrawBitmap(): invalid argument count")

        def Destroy(self):
            pass

    class MemoryDC(_BaseDC):
        def __init__(self, bitmap):
            pass

    class GCDC(_BaseDC):
        def __init__(self, dc):
            pass

    class PaintDC(_BaseDC):
        def __init__(self, window):
            pass

    class Panel:
        def __init__(self, parent, *args, **kwargs):
            self.bound = []

        def Bind(self, event, handler, source=None, id=-1):
            if id != -1 and not isinstance(id, int):
                raise TypeError(
                    "EvtHandler.Connect(): argument 1 has unexpected type "
                    f"'{type(id).__name__}'"
                )
            self.bound.append((event, handler, id))

        def Refresh(self):
            pass

        def GetSize(self):
            return (801, 601)

    wx_mod.Colour = Colour
    wx_mod.Point = Point
    wx_mod.Bitmap = Bitmap
    wx_mod.Brush = Brush
    wx_mod.Pen = Pen
    wx_mod.MemoryDC = MemoryDC
    wx_mod.GCDC = GCDC
    wx_mod.PaintDC = PaintDC
    wx_mod.Panel = Panel
    wx_mod.CallLater = lambda delay, fn: None
    wx_mod.CallAfter = lambda fn, *a, **kw: None
    wx_mod.PostEvent = lambda target, evt: None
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
    frame_mod.ID_COPY_PLUS = _WindowIDRef(9001)
    frame_mod.ID_PASTE_PLUS = _WindowIDRef(9002)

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

        def push(self, command):
            return False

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


def test_helpers_resources_without_pkg_resources(monkeypatch):
    monkeypatch.setitem(sys.modules, "pkg_resources", None)
    with _isolated_modules("pythonturtle.misc.helpers"):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            helpers = importlib.import_module("pythonturtle.misc.helpers")

        assert not any(
            "pkg_resources" in str(w.message) for w in caught
        )
        about_path = helpers.resource_filename("about.txt")
        assert about_path.endswith("about.txt")
        about_text = helpers.resource_string("about.txt")
        assert "PythonTurtle" in about_text or "LOGO" in about_text


def test_turtlewidget_on_paint_uses_int_coordinates(monkeypatch):
    _install_strict_wx_stub(monkeypatch)
    with _isolated_modules(
        "pythonturtle.my_turtle",
        "pythonturtle.turtlewidget",
    ):
        my_turtle = importlib.import_module("pythonturtle.my_turtle")
        turtlewidget = importlib.import_module("pythonturtle.turtlewidget")

        q = queue.Queue()
        t = my_turtle.Turtle()
        t.pos = my_turtle.Vector((12.4, 34.6))
        q.put(t)

        widget = turtlewidget.TurtleWidget(None, q)
        widget.on_paint()


def test_forkedpyshell_bind_converts_window_id_ref_to_int(monkeypatch):
    _install_strict_wx_stub(monkeypatch)
    monkeypatch.setattr(sys, "ps1", ">>> ", raising=False)
    monkeypatch.setattr(sys, "ps2", "... ", raising=False)
    with _isolated_modules("pythonturtle.shelltoprocess.forkedpyshell"):
        forkedpyshell = importlib.import_module(
            "pythonturtle.shelltoprocess.forkedpyshell"
        )
        shell = forkedpyshell.Shell(None, locals={}, execStartupScript=False)
        assert any(item[2] == 9001 for item in shell.bound)
        assert any(item[2] == 9002 for item in shell.bound)
