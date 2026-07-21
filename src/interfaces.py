from ctypes import *
from ctypes.wintypes import *

from winapp.comtypes import *

# Not implemented because not needed
DVTARGETDEVICE = LPVOID
IAdviseSink = LPVOID
IEnumSTATDATA = LPVOID

class FORMATETC(Structure):
    _fields_ = [
        ('cfFormat',            WORD),  # CLIPFORMAT
        ('ptd',                 POINTER(DVTARGETDEVICE)),
        ('dwAspect',            DWORD),
        ('lindex',              LONG),
        ('tymed',               DWORD),
    ]

class STGMEDIUM(Structure):
    _fields_ = [
        ('tymed',               DWORD),
        ('hGlobal',             HGLOBAL),  # actually UNION
        ('pUnkForRelease',      POINTER(IUnknown)),
    ]

class IEnumFORMATETC(IUnknown):
    _case_insensitive_ = True
    _iid_ = GUID('{00000103-0000-0000-C000-000000000046}')
    _idlflags_ = []

IEnumFORMATETC._methods_ = [
    COMMETHOD([], HRESULT, 'Next',
        ( ['in'], ULONG, 'celt' ),
        ( ['in'], POINTER(FORMATETC), 'rgelt' ),
        ( ['in'], POINTER(ULONG), 'pceltFetched' )),

    COMMETHOD([], HRESULT, 'Skip',
        ( ['in'], ULONG, 'celt' )),

    COMMETHOD([], HRESULT, 'Reset'),

    COMMETHOD([], HRESULT, 'Clone',
        ( ['out'], POINTER(POINTER(IEnumFORMATETC)), 'ppenum' )),
]

class IDataObject(IUnknown):
    _case_insensitive_ = True
    _iid_ = GUID('{0000010e-0000-0000-C000-000000000046}')
    _idlflags_ = []

IDataObject._methods_ = [
    COMMETHOD([], HRESULT, 'GetData',
        ( ['in'], POINTER(FORMATETC), 'pformatetcIn' ),
        ( ['out'], POINTER(STGMEDIUM), 'pmedium' )),

    COMMETHOD([], HRESULT, 'GetDataHere',
        ( ['in'], POINTER(FORMATETC), 'pformatetc' ),
        ( ['out', 'in'], POINTER(STGMEDIUM), 'pmedium' )),

    COMMETHOD([], HRESULT, 'QueryGetData',
        ( ['in'], POINTER(FORMATETC), 'pformatetc' )),

    COMMETHOD([], HRESULT, 'GetCanonicalFormatEtc',
        ( ['in'], POINTER(FORMATETC), 'pformatectIn' ),
        ( ['out'], POINTER(FORMATETC), 'pformatetcOut' )),

    COMMETHOD([], HRESULT, 'SetData',
        ( ['in'], POINTER(FORMATETC), 'pformatetc' ),
        ( ['in'], POINTER(STGMEDIUM), 'pmedium' ),
        ( ['in'], BOOL, 'fRelease' )),

    COMMETHOD([], HRESULT, 'EnumFormatEtc',
        ( ['in'], DWORD, 'dwDirection' ),
        ( ['out'], POINTER(POINTER(IEnumFORMATETC)), 'ppenumFormatEtc' )),

    COMMETHOD([], HRESULT, 'DAdvise',
        ( ['in'], POINTER(FORMATETC), 'pformatetc' ),
        ( ['in'], DWORD, 'advf' ),
        ( ['in'], POINTER(IAdviseSink), 'pAdvSink' ),
        ( ['out'], POINTER(DWORD), 'pdwConnection' )),

    COMMETHOD([], HRESULT, 'DUnadvise',
        ( ['in'], DWORD, 'dwConnection' )),

    COMMETHOD([], HRESULT, 'EnumDAdvise',
        ( ['out'], POINTER(POINTER(IEnumSTATDATA)), 'ppenumAdvise' )),
]

class IDropTarget(IUnknown):
    _case_insensitive_ = True
    _iid_ = GUID('{00000122-0000-0000-C000-000000000046}')
    _idlflags_ = []

IDropTarget._methods_ = [
    COMMETHOD([], HRESULT, 'DragEnter',
        ( ['in'], POINTER(IDataObject), 'pDataObj' ),
        ( ['in'], DWORD, 'grfKeyState' ),
        ( ['in'], POINTL, 'pt' ),
        ( ['out', 'in'], LPDWORD, 'pdwEffect' )),

    COMMETHOD([], HRESULT, 'DragOver',
        ( ['in'], DWORD, 'grfKeyState' ),
        ( ['in'], POINTL, 'pt' ),
        ( ['out','in'], LPDWORD, 'pdwEffect' )),

    COMMETHOD([], HRESULT, 'DragLeave'),

    COMMETHOD([], HRESULT, 'Drop',
        ( ['in'], POINTER(IDataObject), 'pDataObj' ),
        ( ['in'], DWORD, 'grfKeyState' ),
        ( ['in'], POINTL, 'pt' ),
        ( ['out', 'in'], LPDWORD, 'pdwEffect' )),
]

class ISequentialStream(IUnknown):
    _case_insensitive_ = True
    _iid_ = GUID('{0c733a30-2a1c-11ce-ade5-00aa0044773d}')
    _idlflags_ = []

ISequentialStream._methods_ = [
    COMMETHOD([], HRESULT, 'Read',
        ( ['in'], LPVOID, 'pv' ),
        ( ['in'], ULONG, 'cb' ),
        ( ['out'], POINTER(ULONG), 'pcbRead' )),

    COMMETHOD([], HRESULT, 'Write',
        ( [], LPVOID, 'pv' ),
        ( ['in'], ULONG, 'cb' ),
        ( [], POINTER(ULONG), 'pcbWritten' )),
]

class STATSTG(Structure):
    _fields_ = [
        ('pwcsName', LPCWSTR),
        ('type', DWORD),
        ('cbSize', ULARGE_INTEGER),
        ('mtime', FILETIME),
        ('ctime', FILETIME),
        ('atime', FILETIME),
        ('grfMode', DWORD),
        ('grfLocksSupported', DWORD),
        ('clsid', GUID),
        ('grfStateBits', DWORD),
        ('reserved', DWORD),
    ]

class IStream(ISequentialStream):
    _case_insensitive_ = True
    _iid_ = GUID('{0000000c-0000-0000-C000-000000000046}')
    _idlflags_ = []

IStream._methods_ = [
    COMMETHOD([], HRESULT, 'Seek',
        ( ['in'], LARGE_INTEGER, 'dlibMove' ),
        ( ['in'], DWORD, 'dwOrigin' ),
        ( [], POINTER(ULARGE_INTEGER), 'plibNewPosition' )),

    COMMETHOD([], HRESULT, 'SetSize',
        ( ['in'], ULARGE_INTEGER, 'libNewSize' )),

    COMMETHOD([], HRESULT, 'CopyTo',
        ( ['in'], POINTER(IStream), 'pstm' ),
        ( ['in'], ULARGE_INTEGER, 'cb' ),
        ( [], POINTER(ULARGE_INTEGER), 'pcbRead' ),
        ( [], POINTER(ULARGE_INTEGER), 'pcbWritten' )),

    COMMETHOD([], HRESULT, 'Commit',
        ( ['in'], DWORD, 'grfCommitFlags' )),

    COMMETHOD([], HRESULT, 'Revert'),

    COMMETHOD([], HRESULT, 'LockRegion',
        ( ['in'], ULARGE_INTEGER, 'libOffset' ),
        ( ['in'], ULARGE_INTEGER, 'cb' ),
        ( ['in'], DWORD, 'dwLockType' )),

    COMMETHOD([], HRESULT, 'UnlockRegion',
        ( ['in'], ULARGE_INTEGER, 'libOffset' ),
        ( ['in'], ULARGE_INTEGER, 'cb' ),
        ( ['in'], DWORD, 'dwLockType' )),

    COMMETHOD([], HRESULT, 'Stat',
        ( ['out'], POINTER(STATSTG), 'pstatstg' ),
        ( ['in'], DWORD, 'grfStatFlag' )),

    COMMETHOD([], HRESULT, 'Clone',
        ( ['out'], POINTER(POINTER(IStream)), 'ppstm' )),
]
