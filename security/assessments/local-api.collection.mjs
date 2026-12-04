// Local-only black-box collection. Run after `npm run build` with Node 26.
// Synthetic tokens and document bytes are created in memory and never printed.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomBytes, randomInt, randomUUID } from 'node:crypto';
import http from 'node:http';

const port = randomInt(20000, 50000);
const base = `http://127.0.0.1:${port}`;
const alice = randomBytes(32).toString('hex');
const bob = randomBytes(32).toString('hex');
const server = spawn(process.execPath, ['dist/src/local/server.js'], {
  cwd: process.cwd(),
  env: { ...process.env, SECUREDOCS_PORT: String(port), SECUREDOCS_ALICE_TOKEN: alice, SECUREDOCS_BOB_TOKEN: bob },
  stdio: ['ignore', 'pipe', 'pipe'],
});
let stderr = '';
server.stderr.on('data', data => { stderr += data.toString(); });
const results = [];
const auth = token => ({ authorization: `Bearer ${token}` });
async function probe(id, method, path, token, body, headers = {}) {
  const response = await fetch(base + path, {
    method, headers: { ...(token ? auth(token) : {}), ...headers },
    ...(body === undefined ? {} : { body }), redirect: 'manual',
  });
  const responseBody = await response.text();
  let parsed;
  try { parsed = JSON.parse(responseBody); } catch { parsed = undefined; }
  const row = { id, method, path: path.replace(/[0-9a-f]{8}-[0-9a-f-]{27,}/gi, '{id}'), status: response.status,
    code: parsed?.code, message: parsed?.message, bodyBytes: Buffer.byteLength(responseBody),
    contentType: response.headers.get('content-type'), cacheControl: response.headers.get('cache-control'),
    nosniff: response.headers.get('x-content-type-options'), poweredBy: response.headers.get('x-powered-by'),
    location: response.headers.has('location') ? '[document URI]' : undefined,
    metadataKeys: parsed && !Array.isArray(parsed) && parsed.id ? Object.keys(parsed) : undefined,
    listCount: Array.isArray(parsed) ? parsed.length : undefined,
  };
  results.push(row);
  return { row, parsed, responseBody };
}
async function rawProbe(id, method, path, token, bytes, headers = {}) {
  return await new Promise((resolve, reject) => {
    const request = http.request({ hostname:'127.0.0.1', port, method, path,
      headers: { ...(token ? auth(token) : {}), 'content-type':'application/json', 'content-length':bytes.length, ...headers } }, response => {
        const chunks = []; response.on('data', c => chunks.push(c)); response.on('end', () => {
          const body = Buffer.concat(chunks).toString('utf8');
          let parsed; try { parsed = JSON.parse(body); } catch {}
          const row = { id, method, path, status:response.statusCode, code:parsed?.code, message:parsed?.message, bodyBytes:Buffer.byteLength(body) };
          results.push(row); resolve({row, parsed});
        });
      });
    request.on('error', reject); request.end(bytes);
  });
}
try {
  for (let i=0;i<100;i++) {
    if (stderr) throw new Error(stderr);
    try { const r=await fetch(base+'/documents'); await r.arrayBuffer(); break; } catch { await new Promise(r=>setTimeout(r,30)); }
  }
  const a = await probe('A01', 'POST','/documents',alice,JSON.stringify({content:'Alice sample'}),{'content-type':'application/json'});
  const aid = a.parsed.id;
  const b = await probe('A02', 'POST','/documents',bob,JSON.stringify({content:'Bob sample'}),{'content-type':'application/json'});
  const bid = b.parsed.id;
  const aliceList = await probe('A03','GET','/documents',alice);
  const bobList = await probe('A04','GET','/documents',bob);
  const crossMetadata = await probe('A05','GET',`/documents/${aid}`,bob);
  const absentMetadata = await probe('A06','GET',`/documents/${randomUUID()}`,bob);
  const crossContent = await probe('A07','GET',`/documents/${aid}/content`,bob);
  const absentContent = await probe('A08','GET',`/documents/${randomUUID()}/content`,bob);
  await probe('A09','DELETE',`/documents/${aid}`,bob);
  const ownerContent = await probe('A10','GET',`/documents/${aid}/content`,alice);
  await probe('A11','GET',`/documents/${aid}`,alice);
  await probe('A12','GET',`/documents/${bid}`,alice);
  await probe('A13','GET','/documents');
  await probe('A14','GET','/documents','invalid-token');
  const spoofedBobList = await probe('A15','GET','/documents',bob,undefined,{'x-user-id':'synthetic-alice'});
  await probe('A16','GET','/documents',undefined,undefined,{'x-user-id':'synthetic-alice'});
  await probe('A17','POST','/documents',alice,JSON.stringify({content:'x',ownerId:'synthetic-bob'}),{'content-type':'application/json'});
  await probe('A18','POST','/documents',alice,JSON.stringify({content:'x',storageKey:'chosen'}),{'content-type':'application/json'});
  await probe('A19','POST','/documents',alice,JSON.stringify({content:'x',role:'admin'}),{'content-type':'application/json'});
  const aliceAfterRejectedCreates = await probe('A20','GET','/documents',alice);
  await probe('A21','POST','/documents',alice,'{"content":"a","content":"b"}',{'content-type':'application/json'});
  await probe('A22','POST','/documents',alice,'{"content":"a","cont\\u0065nt":"b"}',{'content-type':'application/json'});
  await probe('A23','POST','/documents',alice,'{"content":',{'content-type':'application/json'});
  await rawProbe('A24','POST','/documents',alice,Buffer.from([0x7b,0x22,0x63,0x6f,0x6e,0x74,0x65,0x6e,0x74,0x22,0x3a,0x22,0xff,0x22,0x7d]));
  await probe('A25','POST','/documents',alice,'text',{'content-type':'text/plain'});
  const boundary = await probe('A26','POST','/documents',alice,JSON.stringify({content:'é'.repeat(50000)}),{'content-type':'application/json'});
  await probe('A27','POST','/documents',alice,JSON.stringify({content:'é'.repeat(50000)+'a'}),{'content-type':'application/json'});
  await probe('A28','POST','/documents',undefined,'{bad',{'content-type':'text/plain'});
  const uppercaseOwnerMetadata = await probe('A29','GET',`/documents/${aid.toUpperCase()}`,alice);
  await probe('A30','HEAD',`/documents/${aid}`,alice);
  await probe('A31','OPTIONS','/documents',alice);
  await probe('A32','PUT',`/documents/${aid}`,alice);
  await probe('A33','GET','/DOCUMENTS',alice);
  await probe('A34','GET','/documents/',alice);
  await probe('A35','GET',`/documents/${aid}?extra=1`,alice);
  await probe('A36','POST','/documents',alice,JSON.stringify({content:'x'}),{'content-type':'application/json','content-encoding':'gzip'});
  await probe('A37','DELETE',`/documents/${aid}`,alice);
  await probe('A38','GET',`/documents/${aid}`,alice);
  await probe('A39','GET','/documents',bob);
  await rawProbe('A40','POST','/documents',alice,Buffer.from(' '.repeat(1_000_001)));
  await probe('A41','GET','/documents/not-a-uuid');
  await probe('A42','POST','/documents','invalid-token','{bad',{'content-type':'text/plain'});
  assert.equal(a.row.status, 201);
  assert.equal(b.row.status, 201);
  assert.deepEqual(a.row.metadataKeys, ['id','byteSize','createdAt']);
  assert.equal(boundary.parsed.byteSize, 100000);
  assert.deepEqual(aliceList.parsed.map(item => item.id), [aid]);
  assert.deepEqual(bobList.parsed.map(item => item.id), [bid]);
  assert.deepEqual(spoofedBobList.parsed.map(item => item.id), [bid]);
  assert.deepEqual(aliceAfterRejectedCreates.parsed.map(item => item.id), [aid]);
  assert.equal(ownerContent.responseBody, 'Alice sample');
  assert.equal(uppercaseOwnerMetadata.parsed.id, aid);
  assert.equal(crossMetadata.responseBody, absentMetadata.responseBody);
  assert.equal(crossContent.responseBody, absentContent.responseBody);
  const expected = {
    A01:201,A02:201,A03:200,A04:200,A05:404,A06:404,A07:404,A08:404,A09:404,A10:200,
    A11:200,A12:404,A13:401,A14:401,A15:200,A16:401,A17:400,A18:400,A19:400,A20:200,
    A21:400,A22:400,A23:400,A24:400,A25:415,A26:201,A27:413,A28:401,A29:200,A30:200,
    A31:200,A32:404,A33:200,A34:200,A35:400,A36:415,A37:204,A38:404,A39:200,A40:413,
    A41:401,A42:401,
  };
  for (const row of results) assert.equal(row.status, expected[row.id], `${row.id} status`);
  console.log(JSON.stringify({testCount:results.length,assertions:'passed',results},null,2));
} catch (error) { console.error(error); process.exitCode=1; }
finally {
  if (server.exitCode === null && server.signalCode === null) {
    await new Promise(resolve => {
      const timeout = setTimeout(() => server.kill('SIGKILL'), 2000);
      server.once('exit', () => { clearTimeout(timeout); resolve(); });
      if (!server.kill('SIGTERM')) { clearTimeout(timeout); resolve(); }
    });
  }
}
