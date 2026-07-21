import io
import os
import sys
import traceback

APP_NAME = 'DropViewer'
APP_VERSION = 1
APP_DIR = os.path.dirname(__file__)
IS_FROZEN = getattr(sys, 'frozen', False)

if not IS_FROZEN:
    # Force local import
    sys.path.append(APP_DIR)

from winapp.const import *
from winapp.controls.edit import *
from winapp.controls.listbox import *
from winapp.controls.statusbar import *
from winapp.dialogs import *
from winapp.dlls import *
from winapp.image_structs import *
from winapp.mainwin import *

from interfaces import *
from resources import *

if IS_FROZEN:
    HMOD_RESOURCES = kernel32.GetModuleHandleW(None)
else:
    HMOD_RESOURCES = kernel32.LoadLibraryW(os.path.join(APP_DIR, '..', 'resources.dll'))

# CONFIG
BLOCK_WIDTH = 16
MAX_BLOCKS = 400
MAX_DATA_SIZE_MB = 512

KNOWN_FORMATS = {
    CF_BITMAP: 'CF_BITMAP',
    CF_DIB: 'CF_DIB',
    CF_DIBV5: 'CF_DIBV5',
    CF_DIF: 'CF_DIF',
    CF_ENHMETAFILE: 'CF_ENHMETAFILE',
    CF_HDROP: 'CF_HDROP',
    CF_LOCALE: 'CF_LOCALE',
    CF_METAFILEPICT: 'CF_METAFILEPICT',
    CF_OEMTEXT: 'CF_OEMTEXT',
    CF_PALETTE: 'CF_PALETTE',
    CF_PENDATA: 'CF_PENDATA',
    CF_RIFF: 'CF_RIFF',
    CF_SYLK: 'CF_SYLK',
    CF_TEXT: 'CF_TEXT',
    CF_TIFF: 'CF_TIFF',
    CF_UNICODETEXT: 'CF_UNICODETEXT',
    CF_WAVE: 'CF_WAVE'
}

EXTENSIONS = {
    'CF_BITMAP': 'bmp',
    'CF_ENHMETAFILE': 'emf',
    'CF_OEMTEXT': 'txt',
    'CF_TEXT': 'txt',
    'CF_UNICODETEXT': 'txt',
    'CF_WAVE': 'wav',
    'HTML Format': 'html',
    'text/html': 'html',
    'Star Embed Source (XML)': 'odt',
    'Rich Text Format': 'rtf',
}

FMT_FILECONTENTS = user32.RegisterClipboardFormatW('FileContents')


########################################
#
########################################
class App(MainWin, COMObject):
    _com_interfaces_ = [IDropTarget]

    ########################################
    #
    ########################################
    def __init__(self):
        self.formats = {}

        self.COMMAND_MESSAGE_MAP = {
            IDM_SAVE:                   self.save_data,
            IDM_EXIT:                   self.quit,
            IDM_PASTE:                  self.paste,
            IDM_ABOUT:                  self.about,
        }

        super().__init__(
            window_title = f"{APP_NAME} - Drop anything into the window (or hit Ctrl+V to show the clipboard contents)",
            h_accel = user32.LoadAcceleratorsW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
            h_icon = user32.LoadIconW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
            h_menu = user32.LoadMenuW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
        )

        self.listbox = ListBox(
            self,
            left = 5,
            width = 200,
            style = WS_CHILD | WS_VISIBLE | WS_VSCROLL | LBS_NOINTEGRALHEIGHT | LBS_NOTIFY | LBS_OWNERDRAWFIXED | LBS_HASSTRINGS | LBS_SORT,
        )

        self.listbox.set_font('Segoe UI Semibold', 9)
        self.listbox.hide_focus_rects()

        ########################################
        #
        ########################################
        def _on_WM_DRAWITEM(hwnd, wparam, lparam):
            di = cast(lparam, POINTER(DRAWITEMSTRUCT)).contents
            if di.itemID < 0:
                return TRUE
            user32.FillRect(di.hDC, byref(di.rcItem), HIGHLIGHT_BRUSH if di.itemState & ODS_SELECTED else COLOR_WINDOW + 1)
            gdi32.SetTextColor(di.hDC, 0x000000)
            buf = create_unicode_buffer(MAX_PATH)
            user32.SendMessageW(self.listbox.hwnd, LB_GETTEXT, di.itemID, buf)
            format_name = buf.value
            gdi32.SetBkMode(di.hDC, TRANSPARENT)
            if self.formats[format_name] is None:
                gdi32.SetTextColor(di.hDC, 0x808080)
            else:
                gdi32.SetTextColor(di.hDC, 0xffffff if di.itemState & ODS_SELECTED else 0x000000)
            user32.DrawTextW(di.hDC, format_name, len(format_name), byref(di.rcItem), DT_SINGLELINE)
            return TRUE

        self.register_message_callback(WM_DRAWITEM, _on_WM_DRAWITEM)

        self.edit_hex = Edit(
            self,
            left = 205,
            style = WS_CHILD | WS_VISIBLE | WS_HSCROLL | WS_VSCROLL | ES_MULTILINE | ES_WANTRETURN | ES_READONLY, # | WS_BORDER,
        )

        self.edit_hex.set_font('Consolas', 10)
        user32.SendMessageW(self.edit_hex.hwnd, EM_SETMARGINS, EC_LEFTMARGIN, 10)

        self.statusbar = StatusBar(self)

        ########################################
        #
        ########################################
        def _on_WM_SIZE(hwnd, wparam, lparam):
            width, height = lparam & 0xFFFF, (lparam >> 16) & 0xFFFF
            self.statusbar.update_size()
            height -= self.statusbar.height
            self.listbox.set_window_pos(
                width = 200,
                height = height,
                flags = SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE
            )
            self.edit_hex.set_window_pos(
                width = width - 205,
                height = height,
                flags = SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE
            )

        self.register_message_callback(WM_SIZE, _on_WM_SIZE)

        ########################################
        #
        ########################################
        def _on_WM_COMMAND(hwnd, wparam, lparam):
            if lparam == 0:
                command_id = LOWORD(wparam)
                self.COMMAND_MESSAGE_MAP[command_id]()
            elif lparam == self.listbox.hwnd:
                code = HIWORD(wparam)
                if code == LBN_SELCHANGE:
                    idx = user32.SendMessageW(self.listbox.hwnd, LB_GETCURSEL, 0, 0)
                    buf = create_unicode_buffer(MAX_PATH)
                    user32.SendMessageW(self.listbox.hwnd, LB_GETTEXT, idx, buf)
                    format_name = buf.value
                    if format_name in self.formats and self.formats[format_name] is not None:
                        self.show_data(self.formats[format_name])
                        user32.EnableMenuItem(self.h_menu, IDM_SAVE, MF_ENABLED)
                        user32.SetWindowTextW(self.statusbar.hwnd, f'  Size: {len(self.formats[format_name]):,} bytes')
                    else:
                        user32.SetWindowTextW(self.edit_hex.hwnd, '')
                        user32.EnableMenuItem(self.h_menu, IDM_SAVE, MF_GRAYED)
                        user32.SetWindowTextW(self.statusbar.hwnd, '')

        self.register_message_callback(WM_COMMAND, _on_WM_COMMAND)

        self.show()

        # Register as drop target
        ole32.OleInitialize(0)
        hr = ole32.RegisterDragDrop(self.hwnd, cast(self._com_pointers_[IDropTarget._iid_], POINTER(IDropTarget)))

    ########################################
    #
    ########################################
    def IDropTarget_DragEnter(self, data_object, keyState, pt, effect):
        return DROPEFFECT_COPY

    ########################################
    #
    ########################################
    def IDropTarget_DragOver(self, keyState, pt, effect):
        return DROPEFFECT_COPY

    ########################################
    #
    ########################################
    def IDropTarget_DragLeave(self):
        return S_OK

    ########################################
    #
    ########################################
    def IDropTarget_Drop(self, data_object, keyState, pt, effect):
        self.reset_ui()
        user32.SendMessageW(self.listbox.hwnd, WM_SETREDRAW, FALSE, 0)
        self.handle_data_object(data_object)
        for format_name in self.formats.keys():
            user32.SendMessageW(self.listbox.hwnd, LB_ADDSTRING, 0, format_name)
        user32.SendMessageW(self.listbox.hwnd, WM_SETREDRAW, TRUE, 0)
        return S_OK

    ########################################
    #
    ########################################
    def handle_data_object(self, data_object):
        ienum = data_object.EnumFormatEtc(DATADIR_GET)
        while True:
            fmtetc = FORMATETC()
            hr = ienum.Next(1, byref(fmtetc), None)
            if hr:
                break
            fmtetc.lindex = 0 if fmtetc.cfFormat == FMT_FILECONTENTS else -1

            if fmtetc.cfFormat in KNOWN_FORMATS:
                format_name = KNOWN_FORMATS[fmtetc.cfFormat]
            else:
                buf = create_unicode_buffer(MAX_PATH)
                user32.GetClipboardFormatNameW(fmtetc.cfFormat, buf, MAX_PATH)
                format_name = buf.value
            self.formats[format_name] = None

            try:
                stgmedium = data_object.GetData(byref(fmtetc))

                if stgmedium.tymed == TYMED_HGLOBAL:
                    data_size = kernel32.GlobalSize(stgmedium.hGlobal)
                    if data_size > MAX_DATA_SIZE_MB * 1048576:
                        show_message_box(self.hwnd, f"Format '{format_name}' was omitted because its data is larger than {MAX_DATA_SIZE_MB} MB.", 'Data size too large')
                    else:
                        buf = (BYTE * data_size)()
                        data_locked = kernel32.GlobalLock(stgmedium.hGlobal)
                        memmove(buf, data_locked, data_size)
                        kernel32.GlobalUnlock(stgmedium.hGlobal)
                        self.formats[format_name] = bytes(buf)

                elif stgmedium.tymed == TYMED_FILE:
                    print(f"Format '{format_name}' has unsupported data type TYMED_FILE")

                elif stgmedium.tymed == TYMED_ISTREAM:
                    istream = cast(stgmedium.hGlobal, POINTER(IStream))
                    data_size = istream.Stat(0).cbSize
                    if data_size > MAX_DATA_SIZE_MB * 1048576:
                        show_message_box(self.hwnd, f"Format '{format_name}' was omitted because its data is larger than {MAX_DATA_SIZE_MB} MB.", 'Data size too large')
                    else:
                        buf = (BYTE * data_size)()
                        res = istream.Read(buf, data_size)
                        self.formats[format_name] = bytes(buf)
                    if stgmedium.pUnkForRelease:
                        stgmedium.pUnkForRelease.Release()

                elif stgmedium.tymed == TYMED_ISTORAGE:
                    print(f"Format '{format_name}' has unsupported data type TYMED_ISTORAGE")

                elif stgmedium.tymed == TYMED_GDI:
                    # We display the HBITMAP as BMP file.
                    # The following code assumes that HBITMAP in the clipboard is either 1 or 32 BPP, but never 4, 8, or 16.
                    h_bitmap = cast(stgmedium.hGlobal, HBITMAP)

                    bmp = BITMAP()
                    gdi32.GetObjectW(h_bitmap, sizeof(BITMAP), byref(bmp))
                    if ((bmp.bmWidth * bmp.bmBitsPixel) / 8) % 4:
                        data_size = ((((bmp.bmWidth * bmp.bmBitsPixel) // 8) // 4) + 1) * 4 * bmp.bmHeight
                    else:
                        data_size = (bmp.bmWidth * bmp.bmBitsPixel) // 8 * bmp.bmHeight

                    bmi = BITMAPINFO()
                    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER)
                    bmi.bmiHeader.biWidth = bmp.bmWidth
                    bmi.bmiHeader.biHeight = bmp.bmHeight
                    bmi.bmiHeader.biPlanes = 1
                    bmi.bmiHeader.biBitCount = bmp.bmBitsPixel
                    bmi.bmiHeader.biCompression = BI_RGB
                    bmi.bmiHeader.biSizeImage = 0
                    bmi.bmiHeader.biClrImportant = 0

                    hdc = gdi32.CreateCompatibleDC(None)
                    gdi32.SelectObject(hdc, h_bitmap)
                    bits = create_string_buffer(data_size)
                    gdi32.GetDIBits(hdc, h_bitmap, 0, bmp.bmHeight, bits, byref(bmi), DIB_RGB_COLORS)
                    gdi32.DeleteDC(hdc)

                    f = io.BytesIO()
                    f.write(bytes(BMPHEADER()))
                    f.write(bytes(bmi))
                    if bmp.bmBitsPixel == 1:
                        f.write(b'\0\0\0\0\xff\xff\xff\0')
                    f.write(bytes(bits))

                    self.formats[format_name] = f.getvalue()

                elif stgmedium.tymed == TYMED_MFPICT:
                    mfp = cast(stgmedium.hGlobal, POINTER(METAFILEPICT)).contents
                    self.formats[format_name] = bytes(mfp)

                elif stgmedium.tymed == TYMED_ENHMF:
                    data_size = gdi32.GetEnhMetaFileBits(stgmedium.hGlobal, 0, None)
                    if data_size:
                        buf = (BYTE * data_size)() #create_string_buffer(data_size)
                        gdi32.GetEnhMetaFileBits(stgmedium.hGlobal, data_size, buf)
                        self.formats[format_name] = bytes(buf)

            except Exception as e:
                print(f"Unknown error for format '{format_name}':", e)

    ########################################
    #
    ########################################
    def reset_ui(self):
        user32.SendMessageW(self.listbox.hwnd, LB_RESETCONTENT, 0, 0)
        user32.SetWindowTextW(self.edit_hex.hwnd, '')
        user32.EnableMenuItem(self.h_menu, IDM_SAVE, MF_GRAYED)
        user32.SetWindowTextW(self.statusbar.hwnd, '')
        self.formats = {}

    ########################################
    #
    ########################################
    def show_data(self, data):
        data_show = data[:MAX_BLOCKS * BLOCK_WIDTH]
        rows = [data_show[i:i + BLOCK_WIDTH] for i in range(0, len(data_show), BLOCK_WIDTH)]
        lines = [self.hex_line(lineno, row) for lineno, row in enumerate(rows)]
        missing = len(data) - len(data_show)
        if missing:
            lines.append(f'\r\n--> Data display truncated, {missing} more bytes.')
        user32.SetWindowTextW(self.edit_hex.hwnd, '\r\n'.join(lines))

    ########################################
    #
    ########################################
    def hex_line(self, lineno, row):
        return (
            hex(lineno * BLOCK_WIDTH)[2:].zfill(8) +
            'h: ' +
            ''.join(f'{byte:02X} ' for byte in row) +
            '   ' * (BLOCK_WIDTH - len(row)) +
            '; ' +
            ''.join(chr(byte) if 0x20 <= byte < 0x7F else '.' for byte in row)
        )

    ########################################
    #
    ########################################
    def about(self):
        show_message_box(self.hwnd, f'{APP_NAME} v{APP_VERSION}\n\nA simple tool for examining Windows drop data.', 'About')

    ########################################
    #
    ########################################
    def save_data (self):
        idx = user32.SendMessageW(self.listbox.hwnd, LB_GETCURSEL, 0, 0)
        if idx < 0:
            return
        buf = create_unicode_buffer(MAX_PATH)
        user32.SendMessageW(self.listbox.hwnd, LB_GETTEXT, idx, buf)
        format_name = buf.value
        if format_name not in self.formats:
            return

        ext = EXTENSIONS[format_name] if format_name in EXTENSIONS else 'dat'

        filename = show_save_file_dialog(
            hwnd = self.hwnd,
            filter_string = f'{ext.upper()} Files\0*.{ext}\0\0',
            initial_path = f'{format_name}.{ext}'
        )
        if filename:
            with open(filename, 'wb') as f:
                f.write(self.formats[format_name])

    ########################################
    #
    ########################################
    def paste(self):
        self.reset_ui()
        user32.SendMessageW(self.listbox.hwnd, WM_SETREDRAW, FALSE, 0)
        data_object = POINTER(IDataObject)()
        if ole32.OleGetClipboard(byref(data_object)) == S_OK:
            self.handle_data_object(data_object)

        # For unknown reasons OleGetClipboard() sometimes omits some formats,
        # therefor we use EnumClipboardFormats() in a second step.
        user32.OpenClipboard(None)
        format_id = 0
        while True:
            format_id = user32.EnumClipboardFormats(format_id)
            if format_id == 0:
                break
            if format_id in KNOWN_FORMATS:
                format_name = KNOWN_FORMATS[format_id]
            else:
                buf = create_unicode_buffer(MAX_PATH)
                user32.GetClipboardFormatNameW(format_id, buf, 255)
                format_name = buf.value

            if format_name in self.formats and self.formats[format_name] is not None:
                continue

            handle = user32.GetClipboardData(format_id)
            if handle is None:
                continue

            if format_id == CF_ENHMETAFILE:
                data_size = gdi32.GetEnhMetaFileBits(handle, 0, None)
                if data_size:
                    buf = (BYTE * data_size)() #create_string_buffer(data_size)
                    gdi32.GetEnhMetaFileBits(handle, data_size, buf)
                    self.formats[format_name] = bytes(buf)

            elif format_id == CF_METAFILEPICT:
                mfp = cast(handle, POINTER(METAFILEPICT)).contents
                self.formats[format_name] = bytes(mfp)

            else:
                data_size = kernel32.GlobalSize(handle)
                if data_size > MAX_DATA_SIZE_MB * 1048576:
                    show_message_box(self.hwnd, f"Format '{format_name}' was omitted because its data is larger than {MAX_DATA_SIZE_MB} MB.", 'Data size too large')
                else:
                    buf = (BYTE * data_size)()
                    data_locked = kernel32.GlobalLock(handle)
                    memmove(buf, data_locked, data_size)
                    kernel32.GlobalUnlock(handle)
                    self.formats[format_name] = bytes(buf)

        user32.CloseClipboard()

        for format_name in self.formats.keys():
            user32.SendMessageW(self.listbox.hwnd, LB_ADDSTRING, 0, format_name)
        user32.SendMessageW(self.listbox.hwnd, WM_SETREDRAW, TRUE, 0)


########################################
#
########################################
if __name__ == '__main__':
    sys.excepthook = traceback.print_exception
    sys.exit(App().run())
