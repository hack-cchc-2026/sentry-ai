"""Names and readiness checks only. Never return or log configuration values."""
from urllib.parse import urlsplit

GROUPS={
    'OIDC': ('OIDC_ISSUER','WEB_CLIENT_ID','WEB_CLIENT_SECRET','SESSION_SECRET','AUDIENCE'),
    'DEVICE': ('WINDOWS_CLIENT_ID',),
    'EVIDENCE': ('KMS_KEY_ID','STORAGE_ID')
}

class ConfigurationError(ValueError):
    pass

def validate(env):
    def fail(name):
        raise ConfigurationError('Configuración no disponible: '+name)
    def get(name):
        return env.get('SENTRY_'+name,'').strip()
    for prefix in ('NEXT_PUBLIC_','EXPO_PUBLIC_','VITE_','PUBLIC_','REACT_APP_'):
        if any(k.startswith(prefix+'SENTRY_') for k in env):
            fail('variable pública')
    enabled=set()
    for feature,fields in GROUPS.items():
        flag=get(feature+'_ENABLED')
        if flag not in ('','false','true'):
            fail(feature+'_ENABLED')
        if flag!='true':
            continue
        enabled.add(feature)
        for field in fields:
            if not get(field):
                fail(field)
    if not enabled:
        return frozenset()
    if 'OIDC' not in enabled:
        fail('OIDC_ENABLED')
    stage=get('STAGE')
    if stage not in ('preview','production') or stage!=env.get('VERCEL_ENV'):
        fail('STAGE')
    try:
        url=urlsplit(get('OIDC_ISSUER'))
        if (url.scheme!='https' or not url.hostname or url.username is not None
            or url.password is not None or url.query or url.fragment):
            fail('OIDC_ISSUER')
        _=url.port
    except ValueError:
        fail('OIDC_ISSUER')
    if len(get('SESSION_SECRET'))<32 or get('WEB_CLIENT_SECRET')==get('SESSION_SECRET'):
        fail('SESSION_SECRET')
    if 'DEVICE' in enabled and get('WINDOWS_CLIENT_ID')==get('WEB_CLIENT_ID'):
        fail('WINDOWS_CLIENT_ID')
    return frozenset(enabled)
