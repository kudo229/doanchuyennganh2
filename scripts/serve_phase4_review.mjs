// Read-only loopback server: no upload, write, training or approval endpoints.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
let port=8764,file=path.join(root,'experiments/phase4/review-tool/review.html');
try{
  const args=process.argv.slice(2);
  for(let i=0;i<args.length;i++){
    if(args[i]==='--port'&&args[i+1])port=Number(args[++i]);
    else if(args[i]==='--file'&&args[i+1])file=path.resolve(args[++i]);
    else throw Error('Usage: node scripts/serve_phase4_review.mjs [--port NUMBER] [--file HTML]');
  }
  if(!Number.isInteger(port)||port<1024||port>65535)throw Error('Invalid port');
  fs.accessSync(file,fs.constants.R_OK);
  const server=http.createServer((request,response)=>{
    if(![`127.0.0.1:${port}`,`localhost:${port}`].includes(request.headers.host)){response.writeHead(403);response.end();return;}
    if(!['GET','HEAD'].includes(request.method)){response.writeHead(405);response.end();return;}
    if(request.url!=='/'&&request.url!=='/review.html'){response.writeHead(404);response.end();return;}
    response.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store',
      'X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"});
    if(request.method==='HEAD')response.end();else fs.createReadStream(file).pipe(response);
  });
  server.on('error',error=>{console.error(error.message);process.exitCode=1;});
  server.listen(port,'127.0.0.1',()=>console.log(`Review: http://127.0.0.1:${port} (read-only; Ctrl+C to stop)`));
}catch(error){console.error(error.message);process.exitCode=1;}
