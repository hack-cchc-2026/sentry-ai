"""Compile a Windows QR window with only the iPhone preview embedded."""
import base64
import ipaddress
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys

import cv2
import qrcode

HERE=Path(__file__).resolve().parent
def generate(folder,ip,dest):
    addr=ipaddress.IPv4Address(ip)
    if not any(addr in ipaddress.ip_network(x) for x in ['192.168.0.0/16','10.0.0.0/8','172.16.0.0/12']):
        raise ValueError('Use a LAN address')
    with socket.socket() as sock:
        sock.bind((ip,0))
        host=f'{ip}:{sock.getsockname()[1]}'
    prefix='/'+secrets.token_urlsafe(16)+'/'
    url='http://'+host+prefix
    dest.mkdir(exist_ok=True,parents=True)
    (folder/'host').write_bytes(host.encode())
    (folder/'prefix').write_bytes(prefix.encode())
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=18,border=5)
    qr.add_data(url)
    qr.make(fit=True)
    matrix=qr.get_matrix()
    (folder/'matrix').write_bytes(bytes(bit for row in matrix for bit in row))
    qr_path=dest/'QR-Costanera-iPhone.png'
    qr.make_image().save(qr_path)
    decoded,_,_=cv2.QRCodeDetector().detectAndDecode(cv2.imread(str(qr_path)))
    if decoded!=url:raise ValueError('QR round trip failed')
    icon=HERE.parents[2]/'previews'/'sentry-frontend'/'mark.svg'
    page=(HERE/'phone.html').read_text(encoding='utf8').replace('SENTRY_ICON',base64.b64encode(icon.read_bytes()).decode())
    size=f"{(folder/'Costanera.usdz').stat().st_size/1e6:.1f}".replace('.',',')
    (folder/'phone.html').write_text(page.replace('6,7 MB',size+' MB'),encoding='utf8')
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    files={'host':'host','prefix':'prefix','matrix':'matrix','phone':'phone.html',
           'photo':'Conjunto.jpg','model':'Costanera.usdz'}
    subprocess.run([str(compiler),'/nologo','/codepage:65001','/target:winexe','/platform:x64','/optimize+',
        '/r:System.Drawing.dll','/r:System.Windows.Forms.dll','/out:'+str(dest/'SentryCostaneraQR.exe'),
        *[f'/resource:{folder/file},{key}' for key,file in files.items()],str(HERE/'Tabletop.cs')],check=True)
    print('Windows x64 QR compiled. QR round trip OK.',host,'Modules',len(matrix))

if __name__=='__main__':
    generate(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve())
