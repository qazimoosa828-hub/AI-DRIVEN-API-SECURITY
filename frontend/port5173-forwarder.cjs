const http = require('http');

const server = http.createServer((req, res) => {
  const host = (req.headers.host || 'localhost').split(':')[0];
  const targetUrl = `http://${host}${req.url}`;
  res.writeHead(307, {
    'Location': targetUrl,
    'Access-Control-Allow-Origin': '*',
  });
  res.end(`Redirecting to ${targetUrl}`);
});

server.on('error', (err) => {
  console.log('[Forwarder] Port 5173 notice:', err.message);
});

server.listen(5173, '0.0.0.0', () => {
  console.log('[Forwarder] Listening on port 5173 -> Redirects to port 80 (http://api-security.local)');
});
