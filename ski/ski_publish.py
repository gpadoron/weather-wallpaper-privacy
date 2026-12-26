"""Puts a file of the ski resorts on our own server and reads it back. Used by ski_run.py; no keys in here and none on the command line."""
import base64, hashlib, json, os, time, urllib.error, urllib.request
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None                      # the keys go to this address only
OP = urllib.request.build_opener(NoRedirect)
class Answer(RuntimeError):
    def __init__(self, code): super().__init__(f'server answered {code}'); self.code = code
def ask(u, h, data=None, method='GET'):
    for n in range(4):
        try:
            with OP.open(urllib.request.Request(u, data=data, method=method, headers=h), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or n == 3: raise Answer(e.code) from None
        except OSError:
            if n == 3: raise
        time.sleep(5 * (n + 1))
def head(api): return {'x-outside-key': api, 'User-Agent': 'outside-ski/1'}
def by_key(key, machine): return lambda: {'x-outside-agent': key, 'x-outside-machine': machine}
def by_github():
    """GitHub signs who is asking (this repository, this workflow, the main branch) for a few minutes. Nothing is stored anywhere; the server checks the signature."""
    u, t = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'], os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']; assert u.startswith('https://') or u.startswith('http://127.0.0.1:'), 'https only'
    return {'Authorization': 'Bearer ' + json.loads(ask(u + '&audience=outside-ski', {'Authorization': 'Bearer ' + t, 'User-Agent': 'outside-ski/1'}))['value']}
def publish(b, u, api, who):
    """who: by_key(...) or by_github, asked right before the upload.  -> 'same' the same bytes were read back; 'edge' the edge still gives the one before (up to 10 minutes); 'newer' the server has a newer one already and kept it"""
    assert u.startswith('https://') or u.startswith('http://127.0.0.1:'), 'https only'
    try: ask(u, {**head(api), **who(), 'x-ski-sha256': hashlib.sha256(b).hexdigest(), 'content-type': 'text/plain'}, base64.b64encode(b), 'PUT')
    except Answer as e:
        if e.code == 409: return 'newer'
        raise
    return 'same' if ask(u, head(api)) == b else 'edge'
