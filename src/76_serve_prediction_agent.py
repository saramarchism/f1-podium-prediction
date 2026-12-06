"""Local-only web UI; reads frozen predictors and never trains or scores outcomes."""
import argparse
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import parse_qs,urlsplit
from prediction_agent import PodiumAgent
from verified_momentum import ROOT


def make_handler(agent):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass

        def reply(self,status,body,mime='application/json; charset=utf-8'):
            content=json.dumps(body,ensure_ascii=False,allow_nan=False).encode() if isinstance(body,(dict,list)) else body
            self.send_response(status);self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(content)

        def do_GET(self):
            parsed=urlsplit(self.path)
            assets={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),
                    '/style.css':('style.css','text/css; charset=utf-8')}
            try:
                if parsed.path in assets:
                    name,mime=assets[parsed.path];self.reply(200,(ROOT/'web/en'/name).read_bytes(),mime)
                elif parsed.path=='/api/races':self.reply(200,agent.list_races())
                elif parsed.path=='/api/predict':
                    query=parse_qs(parsed.query)
                    if set(query)!={'race_id'} or len(query['race_id'])!=1:raise ValueError('Select exactly one race.')
                    self.reply(200,agent.predict(query['race_id'][0],mode='local_web'))
                else:self.reply(404,dict(error='Page not found.'))
            except ValueError as exc:self.reply(422,dict(error=str(exc)))
            except OSError:self.reply(503,dict(error='A required file is unavailable. Check the installation.'))
    return Handler


def main():
    parser=argparse.ArgumentParser(description='Start the F1 prediction demo on this computer only.')
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Choose a port between 1024 and 65535.')
    agent=PodiumAgent()
    try:server=ThreadingHTTPServer(('127.0.0.1',args.port),make_handler(agent))
    except OSError as exc:parser.exit(2,f'Cannot open local port {args.port}. If the demo is already running, open it in your browser; otherwise try --port 8766. Details: {exc}\n')
    print(f'Agent ready: http://127.0.0.1:{args.port} · Ctrl+C to stop',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
