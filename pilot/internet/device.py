"""Create the pilot's operator key once per Windows profile. Never put it in the build."""
import ctypes as c
from ctypes import wintypes
import os
from pathlib import Path
import secrets


class Blob(c.Structure):
    _fields_=[('size',wintypes.DWORD),('buf',c.c_void_p)]


def protect(raw,decrypt=False):
    source=c.create_string_buffer(raw)
    data=Blob(len(raw),c.addressof(source))
    result=Blob()
    fn=c.windll.crypt32.CryptUnprotectData if decrypt else c.windll.crypt32.CryptProtectData
    if not fn(c.byref(data),None,None,None,None,1,c.byref(result)):
        raise c.WinError()
    try:
        return c.string_at(result.buf,result.size)
    finally:
        c.memset(result.buf,0,result.size)
        c.windll.kernel32.LocalFree(c.c_void_p(result.buf))


def key(name):
    assert name in ('device','qa')
    folder=Path(os.environ['LOCALAPPDATA'])/'SentryEstudioInternet'
    folder.mkdir(exist_ok=True)
    file=folder/(name+'.bin')
    if not file.exists():
        encrypted=protect(secrets.token_urlsafe(32).encode())
        with file.open('xb') as f:
            f.write(encrypted)
    result=protect(file.read_bytes(),True)
    if len(result)!=43:
        raise RuntimeError('Invalid pilot provisioning')
    return result
