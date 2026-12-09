import type {Manifest} from './types';
const base=import.meta.env.BASE_URL+'data/';
export async function manifest():Promise<Manifest>{
 const r=await fetch(base+'manifest.json',{cache:'no-store'});if(!r.ok)throw Error('Manifest unavailable');const x=await r.json() as Manifest;
 if(x.schema_version!==1||!x.checksums||!/^[a-f0-9]{64}$/.test(x.snapshot_id))throw Error('Invalid manifest');
 return x;
}
export function safePath(m:Manifest,path:string):string{if(!/^[a-zA-Z0-9_-]+\.(json|csv)$/.test(path)||!Object.hasOwn(m.checksums,path)||!/^[a-f0-9]{64}$/.test(m.checksums[path]))throw Error('Unlisted snapshot file');return base+path}
export async function checked<T>(m:Manifest,path:string):Promise<T>{
 const r=await fetch(safePath(m,path));if(!r.ok)throw Error('Snapshot file unavailable');
 const bytes=await r.arrayBuffer();const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hash!==m.checksums[path])throw Error('Snapshot integrity failure');
 return JSON.parse(new TextDecoder().decode(bytes)) as T;
}
