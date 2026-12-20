"""No network, credentials or Windows binary required."""
import secrets
import sqlite3
import unittest
from build import database,service

SCENE=dict(active='B',height=239,width=43,depth=44,crown=8,taper=1,twist=0,finish='bronce')


class Pilot(unittest.TestCase):
    def setUp(self):
        self.db=database()
        self.now=100000
        self.owner=self.call('bootstrap','')[1]
        self.room=self.call('start')[0]['room']

    def tearDown(self):
        self.db.close()

    def call(self,action,key=None,**args):
        return service.operate(self.db,dict(action=action,**args),self.owner if key is None else key,
                               now=self.now,bootstrap=True)

    def link(self,role='View'):
        data=dict(proof=secrets.token_hex(32),room=self.room)
        digits=self.call('join','',**data)[0]['digits']
        self.assertTrue(self.call('claim','',**data)[0]['waiting'])
        self.call('approve'+role,room=self.room,digits=digits)
        key=self.call('claim','',**data)[1]
        self.assertRaises(service.Denied,self.call,'claim','',**data)
        return key

    def test_activation_revoked(self):
        def boot():
            return service.operate(self.db,dict(action='bootstrap'),bootstrap=True,activation='fixture',now=self.now)[1]
        old=boot()
        current=boot()
        self.assertRaises(service.Denied,self.call,'session',old)
        self.call('revoke',device=self.call('session',current)[0]['device'])
        self.assertRaises(service.Denied,boot)

    def test_manual_room_code(self):
        data=dict(proof=secrets.token_hex(32),room=self.room[:12])
        digits=self.call('join','',**data)[0]['digits']
        self.call('approveView',room=self.room,digits=digits)
        viewer=self.call('claim','',**data)[1]
        self.assertEqual(self.call('session',viewer)[0]['access'],'viewer')
        self.assertRaises(service.Denied,self.call,'board',viewer)

    def test_member_approval_revocation_and_isolation(self):
        worker=self.link('Inspection')
        wd=self.call('session',worker)[0]['device']
        viewer=self.link()
        self.assertRaises(service.Denied,self.call,'grantMember',worker,device=wd)
        self.assertRaises(service.Denied,self.call,'grantMember',device=self.call('session',viewer)[0]['device'])
        self.assertRaises(service.Denied,self.call,'registerKeyBegin',worker)
        self.call('grantMember',device=wd)
        member=self.call('session',worker)[0]['membership']
        self.assertFalse(member['registered'])
        self.assertRaises(service.Denied,self.call,'grantMember',device=wd)
        for actor in ('sol','leo'):
            key=service.enroll(self.db,actor,'manager',self.now)
            self.assertEqual([],self.call('devices',key)[0]['members'])
            self.assertRaises(service.Denied,self.call,'revokeMember',key,id=member['id'])
        self.call('revokeMember',id=member['id'])
        self.assertRaises(service.Denied,self.call,'board',worker)
        self.assertEqual([],self.call('devices')[0]['members'])

    def test_scope(self):
        self.assertRaises(service.Denied,service.operate,self.db,dict(action='bootstrap'))
        self.assertRaises(service.Denied,self.call,'board',tenant='b')
        self.assertRaises(service.Denied,self.call,'board',actor='luz')
        self.assertRaises(service.Denied,self.call,'board','')
        for actor in ('sol','leo'):
            key=service.enroll(self.db,actor,'manager',self.now)
            self.assertNotIn('room',self.call('session',key)[0])
            self.assertRaises(service.Denied,self.call,'revoke',key,device=self.call('session')[0]['device'])
            self.assertEqual([],self.call('devices',key)[0]['devices'])

    def test_conflicts_and_expiry(self):
        viewer=self.link()
        self.assertRaises(service.Denied,self.call,'board',viewer)
        self.assertRaises(service.Denied,self.call,'sync',viewer,scene=SCENE,room=self.room,version=0)
        self.assertRaises(ValueError,self.call,'sync',scene=dict(SCENE,filename='name'),room=self.room,version=0)
        self.call('sync',scene=SCENE,room=self.room,version=0)
        self.assertRaises(service.Stale,self.call,'sync',scene=None,room=self.room,version=0)
        self.assertEqual(SCENE,self.call('session',viewer)[0]['scene'])
        self.now+=3601
        self.assertRaises(service.Denied,self.call,'session',viewer)
        self.assertNotIn('room',self.call('session')[0])
        self.assertEqual(SCENE,self.call('session')[0]['draft'])

    def test_revocation_and_renewal(self):
        viewer=self.link()
        key=self.link('Own')
        self.call('stop',room=self.room)
        self.assertRaises(service.Denied,self.call,'session',viewer)
        ticket=self.call('renew',key)[1]
        self.assertRaises(service.Denied,self.call,'board',key)
        self.call('revoke',device=self.call('session',ticket)[0]['device'])
        self.assertRaises(service.Denied,self.call,'session',ticket)

    def test_field_after_restart(self):
        worker=self.link('Inspection')
        data=self.call('open',worker,revision='R3')[0]
        item=data['pauses'][0]['id']
        self.assertEqual(item,'EL-01/R3/R4')
        self.assertRaises(service.Denied,self.call,'ack',worker,id=item)
        self.call('ack',id=item)
        self.call('capture',worker,activity='Paneles',total=8,done=5,unit='ud',ref='REF-1')
        self.call('post',worker,body='Prueba',channel='general')
        image=self.db.serialize()
        self.db.close()
        self.db=sqlite3.connect(':memory:')
        self.db.deserialize(image)
        result=self.call('board',worker)[0]
        self.assertEqual(result['progress'][0]['done'],5)
        self.assertTrue(result['plan']['pauses'][0]['ack'])
        self.assertEqual(result['chat']['messages'][0]['text'],'Prueba')
        self.assertRaises(ValueError,self.call,'resolve',id=item,revision='R3',note='Prueba')
        self.assertFalse(self.call('resolve',id=item,revision='R4',note='Prueba')[0]['pauses'])

    def test_materials(self):
        inspector=self.link('Inspection')
        def send(event,lot,key,**data):
            return self.call('lot',key,event=event,lot=lot,request=secrets.token_hex(8),data=data)[0]
        for ref in ('L1','L2'):
            send('receive',ref,inspector,quantity=9,material='panel')
            send('inspect',ref,inspector,spec='PANEL-R2',evidence='E1',matches=ref=='L1')
        self.assertRaises(ValueError,send,'release','L2',self.owner,spec='PANEL-R2',evidence='E1',reason='Prueba')
        send('release','L1',self.owner,spec='PANEL-R2',evidence='E1',reason='Prueba')
        send('install','L1',inspector,quantity=4,zone='Pasillo')
        lots=self.call('board')[0]['lots']
        self.assertFalse(lots[0]['apto'])
        self.assertEqual(lots[1]['cantidad'],5)


if __name__=='__main__':
    unittest.main()
