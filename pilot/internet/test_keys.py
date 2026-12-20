"""Isolated Chrome profile and virtual test authenticator. No Windows Hello prompts."""
from test_live import ROOT,client,post,errors,os,expect,sync_playwright
import secrets
import sys


def exercise(pc,worker):
    room=post(pc,'start')[1]['room']
    proof=dict(room=room,proof=secrets.token_hex(32))
    worker.goto(ROOT+'/obra')
    digits=post(worker,'join',**proof)[1]['digits']
    assert post(pc,'approveInspection',room=room,digits=digits)[0]==200
    assert post(worker,'claim',**proof)[0]==200
    assert post(worker,'registerKeyBegin')[0]==403
    worker_id=post(worker,'session')[1]['device']
    pc.click('#shellbar [data-panel=cuenta]')
    row=pc.locator('#devices .pairRow').filter(has_text=worker_id[:6])
    row.get_by_text('Habilitar cuenta',exact=True).click()
    expect(pc.locator('#members')).to_contain_text('Esperando registro')
    worker.goto(ROOT+'/obra?panel=cuenta')
    worker.click('#enableKey')
    expect(worker.locator('#accountMsg')).to_contain_text('Llave creada')
    print('PASS enrollment on explicit grant with a virtual authenticator')
    worker.click('#leaveTeam')
    expect(worker.locator('#accountMsg')).to_contain_text('Sesión cerrada')
    assert post(worker,'board')[0]==403
    worker.click('#loginKey')
    expect(worker.locator('#accountMsg')).to_contain_text('Sesión iniciada')
    active=post(worker,'session')[1]
    assert active['access']=='inspector' and not active['operator'] and active['device']!=worker_id
    assert post(worker,'board')[0]==200
    assert post(worker,'devices')[0]==403
    assert post(worker,'grantMember',device=worker_id)[0]==403
    print('PASS fresh session after sign-out, retained scope and permissions')
    pc.click('#shellbar [data-panel=inicio]')
    pc.click('#shellbar [data-panel=cuenta]')
    expect(pc.locator('#members')).to_contain_text('Llave activa')
    pc.locator('#members').get_by_text('Revocar cuenta',exact=True).click()
    expect(pc.locator('#members')).not_to_contain_text('Llave activa')
    assert post(worker,'session')[0]==403
    assert post(worker,'loginKeyBegin')[0]==403
    assert post(pc,'stop',room=room)[0]==200
    assert not errors,errors
    print('PASS membership revocation blocks existing and new sessions')


def virtual(browser,offline=None):
    pc=client(browser,1300,820,qa=False) if offline else client(browser,1300,820,native=True)
    worker=client(browser,390,844,qa=not offline)
    if offline:
        offline(pc,True)
        offline(worker,False)
        pc.goto(ROOT+'/obra#win32')
        expect(pc.locator('#member')).to_contain_text('Encargado')
    pc.on('dialog',lambda dialog:dialog.accept())
    cdp=worker.context.new_cdp_session(worker)
    cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator',{'options':dict(protocol='ctap2',transport='internal',
        hasResidentKey=True,hasUserVerification=True,isUserVerified=True,automaticPresenceSimulation=True)})
    try:
        exercise(pc,worker)
    except Exception:
        print('passkey UI',worker.locator('#accountMsg').all_text_contents(),errors[:3])
        raise


def local():
    from build import STAGE,database,service
    from pathlib import Path
    import json
    import mimetypes
    from urllib.parse import urlsplit
    db=database()
    def attach(page,operator):
        state={}
        def handle(route):
            request=route.request
            assert request.url.startswith(ROOT+'/')
            path=urlsplit(request.url).path
            if path=='/api/v2':
                try:
                    result,ticket,_=service.operate(db,request.post_data_json,state.get('ticket',''),
                        bootstrap=operator,browser=state.get('browser'))
                    if ticket is not None:state['ticket']=ticket
                    if '_remember' in result:state['browser']=result.pop('_remember')
                    return route.fulfill(json=dict(result,apiVersion=2))
                except service.Denied:
                    return route.fulfill(status=403,json={'error':'Denegado'})
            file=STAGE/'public'/('obra.html' if path=='/obra' else path.lstrip('/'))
            if not file.is_relative_to(STAGE/'public') or not file.is_file():return route.abort()
            return route.fulfill(path=file,content_type=mimetypes.guess_type(file)[0] or 'application/octet-stream')
        page.route('**/*',handle)
    return attach


if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
        virtual(browser,local() if '--local' in sys.argv else None)
        browser.close()
