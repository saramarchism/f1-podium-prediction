"""Serve separate replay, experimental and evidence pages with explicit audit scope."""
import argparse
import importlib.util
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from delivery_agent import DeliveryAgent
from delivery_integrity import ROOT
from experimental_forecast import ExperimentalForecast
from delivery_feed import DeliveryFeed
from stored_trial import StoredTrial

spec = importlib.util.spec_from_file_location('sections_server', ROOT / 'src/78_serve_separate_sections.py')
sections = importlib.util.module_from_spec(spec); spec.loader.exec_module(sections)


def make_handler(agent, lab):
    parent = sections.make_handler(agent, lab)
    stored = StoredTrial(agent)

    class Handler(parent):
        def do_GET(self):
            parsed = urlsplit(self.path)
            assets = {'/': ('index.html', 'text/html; charset=utf-8'),
                      '/experimental': ('experimental.html', 'text/html; charset=utf-8'),
                      '/audit': ('audit.html', 'text/html; charset=utf-8'),
                      '/app.js': ('app.js', 'application/javascript; charset=utf-8'),
                      '/trial.js': ('trial.js', 'application/javascript; charset=utf-8')}
            try:
                if parsed.path in assets:
                    file, mime = assets[parsed.path]
                    self.reply(200, (ROOT / 'web/delivery' / file).read_bytes(), mime)
                elif parsed.path == '/api/experimental/saved-trial':
                    self.reply(200, stored.response())
                elif parsed.path == '/api/experimental/verify-trial':
                    self.reply(405, dict(error='Use the explicit verification button (POST).'))
                elif parsed.path == '/api/audit':
                    agent._verify_runtime()
                    self.reply(200, agent.delivery_profile['audit_summary'])
                elif parsed.path == '/audit/file':
                    query = parse_qs(parsed.query)
                    if set(query) != {'id'} or len(query['id']) != 1:
                        raise ValueError('Select one audit resource')
                    identifier = query['id'][0]
                    path = agent.delivery_profile['audit_resources'].get(identifier)
                    if path is None:
                        self.reply(404, dict(error='Audit resource not found.')); return
                    agent._verify_runtime()
                    mime = 'text/csv; charset=utf-8' if path.endswith('.csv') else 'text/plain; charset=utf-8'
                    self.reply(200, (ROOT / path).read_bytes(), mime)
                else:
                    super().do_GET()
            except ValueError as exc:
                self.reply(422, dict(error=str(exc)))
            except OSError:
                self.reply(503, dict(error='A delivered artifact is unavailable. Verify the package.'))
        def do_POST(self):
            if urlsplit(self.path).path != '/api/experimental/verify-trial':
                return super().do_POST()
            try:
                self.reply(200, stored.verify_calculation())
            except ValueError as exc:
                self.reply(422, dict(error=str(exc)))
            except OSError:
                self.reply(503, dict(error='Recorded trial is unavailable. Verify the package.'))
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Choose a port between 1024 and 65535.')
    agent = DeliveryAgent()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(agent, ExperimentalForecast(agent, feed=DeliveryFeed())))
    print(f'Delivery agent: http://127.0.0.1:{args.port}/ · Audit: /audit · Experimental: /experimental', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
