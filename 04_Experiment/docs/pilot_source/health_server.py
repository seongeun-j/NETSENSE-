from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

class HealthHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/health":
            body = json.dumps({
                "service": "NETSENSE",
                "status": "UP"
            }).encode("utf-8")

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

if __name__ == "__main__":
    server = ThreadingHTTPServer(
        ("10.200.0.2", 8080),
        HealthHandler
    )
    print("NETSENSE Health Server Started", flush=True)
    server.serve_forever()
