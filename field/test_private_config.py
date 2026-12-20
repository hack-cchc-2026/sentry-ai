import unittest
from private_config import validate,ConfigurationError

class Config(unittest.TestCase):
    def setUp(self):
        self.mock={'VERCEL_ENV':'preview','SENTRY_STAGE':'preview','SENTRY_OIDC_ENABLED':'true',
          'SENTRY_OIDC_ISSUER':'https://id.invalid','SENTRY_WEB_CLIENT_ID':'web-test',
          'SENTRY_WEB_CLIENT_SECRET':'test-only-fake','SENTRY_AUDIENCE':'api.invalid',
          'SENTRY_SESSION_SECRET':'synthetic-only-'*3}

    def test_missing_and_disabled(self):
        self.assertFalse(validate({}))
        self.assertEqual(validate(self.mock),{'OIDC'})
        for name in self.mock:
            with self.subTest(name=name):
                if name=='SENTRY_OIDC_ENABLED':
                    continue
                with self.assertRaises(ConfigurationError):
                    validate({k:v for k,v in self.mock.items() if k!=name})

    def test_no_leak_or_cross_environment(self):
        for key,value in [('SENTRY_STAGE','production'),('SENTRY_OIDC_ISSUER','http://test.invalid'),
                          ('SENTRY_SESSION_SECRET','short'),('EXPO_PUBLIC_SENTRY_WEB_CLIENT_SECRET','fake'),
                          ('SENTRY_DEVICE_ENABLED','true'),('SENTRY_EVIDENCE_ENABLED','true')]:
            with self.assertRaises(ConfigurationError) as err:
                validate({**self.mock,key:value})
            self.assertNotIn(self.mock['SENTRY_WEB_CLIENT_SECRET'],str(err.exception))

    def test_managed_reference(self):
        self.mock.update(SENTRY_DEVICE_ENABLED='true',SENTRY_WINDOWS_CLIENT_ID='desktop-test',
            SENTRY_EVIDENCE_ENABLED='true',SENTRY_KMS_KEY_ID='mock-reference',SENTRY_STORAGE_ID='mock-storage')
        self.assertEqual(validate(self.mock),{'DEVICE','OIDC','EVIDENCE'})

    def test_route_remains_closed(self):
        from api.docs import handler
        from unittest.mock import Mock,patch
        import os
        for env,expected in [({},401),(self.mock,401),({'SENTRY_OIDC_ENABLED':'true'},503)]:
            request=Mock()
            with patch.dict(os.environ,env,clear=True):
                handler.do_GET(request)
            request.send_error.assert_called_once_with(expected)
            request.wfile.write.assert_not_called()
