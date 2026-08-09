from django.conf import settings
from django.test import Client

# Allow testserver host for Django test client requests
try:
    if isinstance(settings.ALLOWED_HOSTS, (list, tuple)):
        if 'testserver' not in settings.ALLOWED_HOSTS:
            settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ['testserver']
    else:
        settings.ALLOWED_HOSTS = ['testserver']
except Exception:
    settings.ALLOWED_HOSTS = ['testserver']

print('ALLOWED_HOSTS now:', settings.ALLOWED_HOSTS)

c = Client()

pw = 'Testpass123!'

def try_access(username, password, url):
    logged_in = c.login(username=username, password=password)
    resp = c.get(url)
    snippet = ''
    try:
        snippet = resp.content.decode('utf-8')[:300].replace('\n',' ')
    except Exception:
        snippet = '<non-text content>'
    print(username + ' | login_ok=' + str(bool(logged_in)) + ' | GET ' + url + ' | status=' + str(resp.status_code))
    print('snippet: ' + snippet)

print('\n--- Re-checking role pages ---')
try_access('admin@example.com', pw, '/dealers/admin-dashboard/')
try_access('dealer1@example.com', pw, '/dealers/dashboard/')
try_access('seller1@example.com', pw, '/sellers/dashboard/')

print('\n--- Negative checks ---')
try_access('seller1@example.com', pw, '/dealers/dashboard/')
try_access('dealer1@example.com', pw, '/dealers/admin-dashboard/')

print('\nDone')
