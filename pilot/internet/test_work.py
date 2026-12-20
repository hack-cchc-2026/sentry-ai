"""Additional synthetic cross-client transactions on the QA deployment only."""
from test_live import *
import ezdxf
import io


def check(page,action,**body):
    status,result=post(page,action,**body)
    if status!=200:
        raise RuntimeError(action,status,result.get('error'))
    return result


def work(pc,mobile):
    # Validate that QA provisioning works before creating a synthetic room.
    assert check(pc,'session')['site']=='norte'
    room=check(pc,'start')['room']
    mobile.goto(ROOT+'/obra')
    pairing=dict(room=room,proof=secrets.token_hex(32))
    digits=check(mobile,'join',**pairing)['digits']
    check(pc,'approveInspection',room=room,digits=digits)
    check(mobile,'claim',**pairing)
    mobile.goto(ROOT+'/obra?panel=equipo')
    expect(mobile.locator('#sheetState')).to_contain_text('vigente')
    current=check(pc,'board')['plan']['current']
    ref='P-'+secrets.token_hex(3)
    mobile.click('[data-tab=stock]')
    mobile.fill('#receive [name=lot]',ref)
    mobile.fill('#receive [name=quantity]','10')
    mobile.click('#receive button')
    expect(mobile.locator('#lots')).to_contain_text(ref)
    data={'spec':'PANEL-R2','evidence':ref,'matches':True}
    check(mobile,'lot',lot=ref,event='inspect',request=secrets.token_hex(8),data=data)
    assert post(mobile,'lot',lot=ref,event='release',request=secrets.token_hex(8),data={})[0]==403
    pc.click('#inicio .linked')
    pc.click('[data-tab=stock]')
    row=pc.locator('#lots article').filter(has_text=ref)
    expect(row).to_contain_text('0 ud disponibles')
    row.get_by_text('Liberar',exact=True).click()
    expect(row).to_contain_text('10 ud disponibles')
    check(mobile,'lot',lot=ref,event='install',request=secrets.token_hex(8),data=dict(quantity=2,zone='Z-01'))
    pc.click('#refreshBoard')
    expect(row).to_contain_text('8 ud disponibles')
    print('PASS inspect, retain, release, install, balance by role')
    mobile.click('[data-tab=channel]')
    mobile.fill('#sendTeam [name=body]','Control '+ref)
    mobile.click('#sendTeam button')
    expect(mobile.locator('#messages')).to_contain_text(ref)
    pc.click('[data-tab=channel]')
    pc.click('#refreshBoard')
    expect(pc.locator('#messages')).to_contain_text(ref)
    print('PASS scoped message delivered')
    data=check(pc,'board')['plan']
    revision='R'+str(1+max(int(k[1:]) for k in [current,*data['plans']]))
    doc=ezdxf.new('R2010',units=4)
    for a,b in [((0,0),(200,0)),((200,0),(200,100)),((200,100),(0,100)),((0,100),(0,0))]:
        doc.modelspace().add_line(a,b)
    stream=io.StringIO()
    doc.write(stream)
    pc.click('[data-tab=drawing]')
    pc.click('#newSheet summary')
    pc.fill('#uploadDraft [name=revision]',revision)
    pc.fill('#uploadDraft [name=origin]','Prueba de integración')
    pc.set_input_files('#uploadDraft [name=source]',dict(name='QA.dxf',mimeType='application/dxf',buffer=stream.getvalue().encode('ascii')))
    pc.click('#uploadDraft button')
    expect(pc.locator('#revisions')).to_contain_text(revision+' · Pendiente')
    assert revision not in check(mobile,'board')['plan']['plans']
    assert post(mobile,'publish',revision=revision,previous=current,sha256='bad',confirmed=True)[0]==403
    pc.click('[data-tab=quote]')
    pc.select_option('#calculate select',revision)
    for name,val in dict(initial=1000000,count=4,stock=1300,buy=2000,labor=3000,redo=0).items():
        pc.fill('#calculate [name='+name+']',str(val))
    pc.click('#calculate button')
    expect(pc.locator('#costs')).to_contain_text(revision+' · Estimación')
    assert check(pc,'board')['estimates'][0]['solicitud']['resultado']['presupuesto']['total']==1008200
    pc.click('[data-tab=drawing]')
    pc.get_by_text('Publicar '+revision,exact=True).click()
    expect(pc.locator('#sheetState')).to_contain_text(revision+' vigente')
    mobile.click('[data-tab=drawing]')
    mobile.click('#refreshBoard')
    expect(mobile.locator('#sheetState')).to_contain_text(revision+' vigente')
    expect(mobile.locator('#revisions svg')).to_be_visible()
    assert post(pc,'resolve',id='EL-01/'+current+'/'+revision,note='Test',revision=current)[0]==400
    pc.screenshot(path=ART/'dxf.png')
    print('PASS uploaded DXF, authorized budget and publication, stale review denied')
    check(pc,'stop',room=room)
    assert not errors,errors


if __name__=='__main__':
    with sync_playwright() as p:
        chrome=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
        pc=client(chrome,1024,640,True)
        mobile=client(chrome,390,844)
        pc.on('dialog',lambda d:d.accept('Prueba de integración') if d.type=='prompt' else d.accept())
        try:
            work(pc,mobile)
        except Exception:
            for page in (pc,mobile):
                print(page.locator('#teamMsg').all_text_contents())
            print(errors[:4])
            raise
        finally:
            chrome.close()
