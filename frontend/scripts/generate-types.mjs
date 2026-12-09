import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {compile} from 'json-schema-to-typescript';
import {fileURLToPath} from 'node:url';
const root=new URL('../../',import.meta.url);
const dest=new URL('../src/generated/',import.meta.url);
await mkdir(dest,{recursive:true});
for(const [name,title] of Object.entries({receipt:'ReceiptRecord',issue:'IssueRecord',prediction:'PredictionRecord',label:'LabelRecord',evaluation:'EvaluationRecord',snapshot:'SnapshotRecord',health:'HealthRecord'})){
 const schema=JSON.parse(await readFile(new URL('schemas/'+name+'.schema.json',root),'utf8'));
 schema.title=title;
 const text=await compile(schema,title,{bannerComment:'// Generated from repository JSON schema; do not edit.'});
 await writeFile(new URL(name+'.ts',dest),text);
}
console.log('GENERATED_CONTRACT_TYPES',7);
