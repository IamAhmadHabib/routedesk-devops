"""Submit the build's tagged images to Docker Engine. Fail on any registry error."""
import sys
import json
import base64
import http.client
import socket
import pathlib
import subprocess
import re


class Engine(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(180)
        self.sock.connect('/var/run/docker.sock')


def publish(image, tag, token):
    auth = {'registrytoken': token, 'serveraddress': 'https://index.docker.io/v1/'}
    encoded = base64.urlsafe_b64encode(json.dumps(auth).encode()).decode()
    c = Engine('localhost')
    c.request('POST', f'/images/{image}/push?tag={tag}', body=b'',
              headers={'X-Registry-Auth': encoded})
    r = c.getresponse()
    if r.status != 200:
        raise RuntimeError(f'{image}: HTTP {r.status} from Docker Engine')
    for raw in r:
        line = json.loads(raw)
        if line.get('error'):
            raise RuntimeError(line['error'])
    c.close()
    digests = json.loads(subprocess.check_output([
        'docker', 'image', 'inspect', image + ':' + tag, '-f', '{{json .RepoDigests}}']))
    digest = next(d for d in digests if d.startswith(image + '@sha256:'))
    assert re.fullmatch('[a-f0-9]{64}', digest.split(':')[-1])
    print(image + ':' + tag, digest, flush=True)
    return digest


if __name__ == '__main__':
    tag = sys.argv[1]
    grants = pathlib.Path('/run/jenkins/rd-grants')
    if grants.exists():
        tokens = json.loads(grants.read_text())
        grants.unlink()
    else:
        tokens = {}
    results = {}
    for service in ['planner', 'dispatch', 'web', 'web-v2']:
        image = 'iamahmadhabib/routedesk-' + service.split('-')[0]
        version = tag + ('-v2' if service == 'web-v2' else '')
        if tokens:
            digest = publish(image, version, tokens[image])
        else:
            subprocess.run(['docker', 'push', image + ':' + version], check=True)
            digest = subprocess.check_output(['docker', 'inspect', '-f',
                '{{index .RepoDigests 0}}', image + ':' + version], text=True).strip()
        results[service] = [image + ':' + version, digest]
    pathlib.Path('reports/images.json').write_text(json.dumps(results, indent=2))
