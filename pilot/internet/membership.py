"""Opt-in, manager-approved pilot memberships. Never collect names, passwords or biometrics."""
import hmac
import json
import re
import secrets
from urllib.parse import urlsplit

import field

LIFETIME=30*86400
ORIGIN='https://sentry-estudio-obra.vercel.app'
RP=urlsplit(ORIGIN).hostname


def setup(db):
    db.execute('''CREATE TABLE IF NOT EXISTS members (
        id TEXT PRIMARY KEY, tenant TEXT, site TEXT, actor TEXT, access TEXT, browser TEXT UNIQUE,
        credential BLOB UNIQUE, publickey BLOB, counter INTEGER, expires INTEGER, revoked INTEGER DEFAULT 0,
        challenge BLOB, deadline INTEGER, purpose TEXT)''')
    db.execute('CREATE TABLE IF NOT EXISTS member_sessions (device TEXT PRIMARY KEY, member TEXT)')
    db.execute('''CREATE TABLE IF NOT EXISTS account_history (
        seq INTEGER PRIMARY KEY, tenant TEXT, site TEXT, device TEXT, member TEXT, event TEXT, stamp INTEGER)''')


def event(db,scope,device,member,action,now):
    db.execute('INSERT INTO account_history(tenant,site,device,member,event,stamp) VALUES(?,?,?,?,?,?)',
               (*scope,device,member,action,now))


def check_session(db,device,actor,access,now):
    from service import allow
    info=db.execute('''SELECT m.id,m.tenant,m.site,m.actor,m.access,m.expires,m.revoked
        FROM member_sessions x JOIN members m ON m.id=x.member WHERE x.device=?''',(device,)).fetchone()
    if info:
        allow(info[1:5]==(*field.MEMBERS[actor][:2],actor,access) and info[5]>now and not info[6])
    return info


def account(db,device):
    return db.execute('SELECT member FROM member_sessions WHERE device=?',(device,)).fetchone()


def root(db,device,manager):
    return bool(manager and db.execute('SELECT 1 FROM sessions WHERE device=? AND parent IS NULL',(device,)).fetchone())


def describe(db,device,scope,now):
    row=db.execute('''SELECT m.id,m.expires,m.credential IS NOT NULL FROM member_sessions x
        JOIN members m ON m.id=x.member WHERE x.device=? AND m.tenant=? AND m.site=? AND m.expires>? AND NOT m.revoked''',
        (device,*scope,now)).fetchone()
    if row:return dict(id=row[0],expires=row[1],registered=bool(row[2]))


def list_accounts(db,scope,now):
    accounts=db.execute('''SELECT id,access,expires,credential IS NOT NULL FROM members
         WHERE tenant=? AND site=? AND expires>? AND NOT revoked ORDER BY expires DESC''',(*scope,now))
    return [dict(id=a,access=r,expires=t,registered=bool(s)) for a,r,t,s in accounts]


def grant(db,device,target,scope,now):
    from service import allow
    row=db.execute('''SELECT actor,access FROM sessions WHERE device=? AND parent=? AND expires>?
        AND access IN ('manager','inspector')''',(target,device,now)).fetchone()
    allow(row and field.MEMBERS[row[0]][:3]==(*scope,row[1]) and not account(db,target))
    member=secrets.token_hex(16)
    with db:
        db.execute('INSERT INTO members(id,tenant,site,actor,access,expires) VALUES(?,?,?,?,?,?)',
                   (member,*scope,*row,now+LIFETIME))
        db.execute('INSERT INTO member_sessions VALUES(?,?)',(target,member))
        event(db,scope,device,member,'grant',now)
    return {'ok':True},None,True


def revoke(db,device,member,scope,now):
    from service import allow,stop
    with db:
        count=db.execute('''UPDATE members SET revoked=1,challenge=NULL,browser=NULL,publickey=NULL,credential=NULL
            WHERE id=? AND tenant=? AND site=? AND revoked=0''',(member,*scope)).rowcount
        allow(count==1)
        ids=[r[0] for r in db.execute('SELECT device FROM member_sessions WHERE member=?',(member,))]
        for target in ids:
            db.execute('UPDATE sessions SET ticket=NULL,expires=0 WHERE device=?',(target,))
            db.execute('UPDATE installations SET revoked=1 WHERE id=?',(target,))
        owned=db.execute('SELECT owner,room FROM channel WHERE tenant=? AND site=?',scope).fetchone()
        event(db,scope,device,member,'revoke',now)
    if owned and owned[0] in ids:stop(db,owned[1])
    return {'ok':True},None,True


def ceremony(db,action,body,now,device=None,browser=None):
    from service import allow,Denied,token,digest,enroll,identity
    import webauthn as wa
    from webauthn.helpers.structs import (AuthenticatorSelectionCriteria,UserVerificationRequirement,
                                          PublicKeyCredentialDescriptor,ResidentKeyRequirement)
    register=action.startswith('registerKey')
    if register:
        binding=account(db,device)
        allow(binding)
        lookup='id=? AND credential IS NULL'
        param=binding[0]
        purpose='create'
    else:
        allow(browser and re.fullmatch('[A-Za-z0-9_-]{43}',browser))
        lookup='browser=? AND credential IS NOT NULL'
        param=digest(browser)
        purpose='get'
    row=db.execute('''SELECT id,tenant,site,actor,access,expires,credential,publickey,counter,challenge,deadline,purpose
        FROM members WHERE revoked=0 AND expires>? AND '''+lookup,(now,param)).fetchone()
    allow(row)
    member,tenant,site,actor,access,expires,cid,pk,counter,challenge,deadline,kind=row
    scope=(tenant,site)
    allow(field.MEMBERS.get(actor,())[:3]==(*scope,access))
    if action.endswith('Begin'):
        required=UserVerificationRequirement.REQUIRED
        if register:
            options=wa.generate_registration_options(rp_id=RP,rp_name='SENTRY · Piloto',
                user_id=bytes.fromhex(member),user_name='Norte-'+member[:8],
                authenticator_selection=AuthenticatorSelectionCriteria(
                    user_verification=required,resident_key=ResidentKeyRequirement.PREFERRED))
        else:
            options=wa.generate_authentication_options(rp_id=RP,user_verification=required,
                allow_credentials=[PublicKeyCredentialDescriptor(id=cid)])
        with db:
            db.execute('UPDATE members SET challenge=?,deadline=?,purpose=? WHERE id=?',
                       (options.challenge,now+90,purpose,member))
        return {'options':json.loads(wa.options_to_json(options))},None,True
    allow(challenge and deadline>now and purpose==kind and type(body.get('credential')) is dict)
    params=dict(credential=body['credential'],expected_challenge=challenge,expected_rp_id=RP,
                expected_origin=ORIGIN,require_user_verification=True)
    try:
        if register:
            checked=wa.verify_registration_response(**params)
        else:
            checked=wa.verify_authentication_response(**params,credential_public_key=pk,credential_current_sign_count=counter)
            if not hmac.compare_digest(checked.credential_id,cid):raise Denied()
    except Exception:
        raise Denied() from None
    with db:
        changed=db.execute('UPDATE members SET challenge=NULL,purpose=NULL,deadline=NULL WHERE id=? AND challenge=?',
                           (member,challenge)).rowcount
        allow(changed==1)
        if register:
            key=token()
            db.execute('UPDATE members SET credential=?,publickey=?,counter=?,browser=? WHERE id=?',
                       (checked.credential_id,checked.credential_public_key,checked.sign_count,digest(key),member))
            event(db,scope,device,member,'register',now)
            return {'ok':True,'_remember':key},None,True
        db.execute('UPDATE members SET counter=? WHERE id=?',(checked.new_sign_count,member))
    ticket=enroll(db,actor,access,now,parent=member)
    dev=identity(db,ticket,now)[0]
    with db:
        db.execute('INSERT INTO member_sessions VALUES(?,?)',(dev,member))
        db.execute('UPDATE sessions SET expires=MIN(expires,?) WHERE device=?',(expires,dev))
        event(db,scope,dev,member,'login',now)
    return {'ok':True},ticket,True
