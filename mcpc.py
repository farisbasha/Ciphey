"""mcpc.py: a tiny MCP stdio client for experiments."""
import json, subprocess


class Mcp:
    def __init__(self, binary):
        self.p = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.n = 0
        self.info = self.ask('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'eval', 'version': '1'}})
        self.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})

    def send(self, m):
        self.p.stdin.write(json.dumps(m) + '\n')
        self.p.stdin.flush()

    def ask(self, method, params):
        self.n += 1
        self.send({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params})
        while True:
            r = json.loads(self.p.stdout.readline())
            if r.get('id') == self.n and 'method' not in r:
                if 'error' in r:
                    return {'rpc_error': r['error']}
                return r['result']

    def tools(self):
        return self.ask('tools/list', {})['tools']

    def call(self, name, **arguments):
        return self.ask('tools/call', {'name': name, 'arguments': arguments})

    def close(self):
        self.p.stdin.close()
        self.p.wait()
