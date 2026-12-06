"""Distinct historical and experimental routes; frozen scientific workflow unchanged."""
import argparse
import importlib.util
import json
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs,urlsplit

from experimental_forecast import ExperimentalForecast
from prediction_agent import PodiumAgent
from verified_momentum import ROOT

spec=importlib.util.spec_from_file_location('historical_server_v2',ROOT/'src/76_serve_prediction_agent.py')
historical=importlib.util.module_from_spec(spec);spec.loader.exec_module(historical)


def make_handler(agent,lab):
    parent=historical.make_handler(agent)
    class Handler(parent):
        def experiment_selection(self):
            query=parse_qs(urlsplit(self.path).query)
            if set(query)!={'year','round'} or any(len(v)!=1 for v in query.values()):raise ValueError('Select one experimental season and round.')
            return int(query['year'][0]),int(query['round'][0])

        def do_GET(self):
            path=urlsplit(self.path).path
            files={'/':('index.html','text/html; charset=utf-8'),'/experimental':('experimental.html','text/html; charset=utf-8'),
                '/lab.js':('lab.js','application/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
            try:
                if path in files:
                    name,mime=files[path];self.reply(200,(ROOT/'web/v3'/name).read_bytes(),mime)
                elif path=='/api/experimental/races':self.reply(200,lab.races())
                elif path=='/api/experimental/status':self.reply(200,lab.status(*self.experiment_selection()))
                elif path=='/api/experimental/forecast':self.reply(405,dict(error='Use the explicit forecast button (POST).'))
                else:super().do_GET()
            except (ValueError,KeyError,TypeError) as exc:self.reply(422,dict(error=str(exc)))
            except OSError:self.reply(503,dict(error='Experimental data unavailable; the verified historical section is unchanged.'))

        def do_POST(self):
            if urlsplit(self.path).path!='/api/experimental/forecast':self.reply(404,dict(error='Page not found.'));return
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=1024:raise ValueError('Invalid experimental request size.')
                payload=json.loads(self.rfile.read(length))
                if set(payload)!={'year','round'}:raise ValueError('Select one experimental season and round.')
                self.reply(200,lab.predict(int(payload['year']),int(payload['round'])))
            except (ValueError,KeyError,TypeError) as exc:self.reply(422,dict(error=str(exc)))
            except OSError:self.reply(503,dict(error='The experimental forecast could not be saved. No result was issued.'))
    return Handler


def main():
    parser=argparse.ArgumentParser(description='Separate verified historical replay and optional experimental forecasts.')
    parser.add_argument('--port',type=int,default=8765);args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Choose a port between 1024 and 65535.')
    agent=PodiumAgent();lab=ExperimentalForecast(agent)
    try:server=ThreadingHTTPServer(('127.0.0.1',args.port),make_handler(agent,lab))
    except OSError as exc:parser.exit(2,f'Cannot open local port {args.port}. Try --port 8766. Details: {exc}\n')
    print(f'Historical: http://127.0.0.1:{args.port}/ · Experimental: http://127.0.0.1:{args.port}/experimental',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
