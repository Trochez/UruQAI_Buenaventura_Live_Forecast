import {test,expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const m=JSON.parse(readFileSync('public/data/manifest.json','utf8'));
const latest=JSON.parse(readFileSync('public/data/'+m.latest,'utf8'));
test('real snapshot, no fabricated forecast, navigation and keyboard',async({page})=>{
 await page.goto('./');await expect(page.getByRole('heading',{name:'Buenaventura'})).toBeVisible();
 await expect(page.getByText(/NO-GO científico y operacional/)).toBeVisible();
 if(latest.issue===null){await expect(page.getByRole('heading',{name:'Sin pronósticos prospectivos todavía'})).toBeVisible();}else{await expect(page.getByText('ATQCE',{exact:true}).first()).toBeVisible();}
 await page.getByRole('button',{name:'Desempeño'}).click();await expect(page.getByText('ATQCE V8.5',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Historial'}).click();await expect(page.getByRole('link',{name:'Ledger CSV'})).toBeVisible();
 await page.getByRole('button',{name:'Estado'}).click();await expect(page.getByText('Última emisión',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Metodología'}).click();await expect(page.getByRole('link',{name:'Protocolo completo'})).toBeVisible();
 await page.getByRole('button',{name:'Change language / Cambiar idioma'}).click();await expect(page.getByRole('heading',{name:'Methodology and sources'})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});

test('historical replay displays actual 24/48/72h outcomes separately',async({page})=>{await page.goto('./');await page.getByRole('button',{name:'Simulación histórica'}).click();await expect(page.getByRole('heading',{name:'Simulación histórica V8.8-F'})).toBeVisible();await expect(page.getByText(/RETROSPECTIVO/)).toBeVisible();await expect(page.getByText('ERA5-Land acumulado:',{exact:false})).toHaveCount(3);await expect(page.getByText('ATQCE',{exact:true})).toHaveCount(3);await page.getByLabel('Emisión histórica').selectOption({index:0});await expect(page.getByText('LightGBM',{exact:true})).toHaveCount(3);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();});

test('dark theme and original model-only rolling presentation',async({page})=>{await page.goto('./');await expect(page.getByRole('heading',{name:'Buenaventura'})).toBeVisible();expect(await page.evaluate(()=>getComputedStyle(document.documentElement).colorScheme)).toBe('dark');await expect(page.getByText(/Híbrido kernel cuántico 96 h/)).toHaveCount(0);if(latest.rolling){await expect(page.getByRole('heading',{name:'Pronóstico futuro actualizado'})).toBeVisible();await expect(page.getByText('ATQCE V8.8-F',{exact:false})).toHaveCount(3);await expect(page.getByText('LightGBM V8.8-F',{exact:false})).toHaveCount(3);}});

test('real alert flags match visible forecast and red border',async({page})=>{
 await page.goto('./');
 await expect(page.getByRole('heading',{name:'Buenaventura'})).toBeVisible();
 if(latest.rolling){
  await expect(page.getByRole('heading',{name:'Pronóstico futuro actualizado'})).toBeVisible();
  for(const h of [24,48,72]){
   const expected=(latest.rolling.published_rows||latest.rolling.frozen_preview.rows).some((p:any)=>p.horizon===h&&['lightgbm','hybrid'].includes(p.model)&&p.alert===true);
   const card=page.locator('.rolling article[data-horizon="'+h+'"]');
   await expect(card.locator('.forecast-status')).toHaveAttribute('data-alert',String(expected));
   await expect(card).toHaveCSS('border-top-color',expected?'rgb(248, 113, 113)':'rgb(44, 61, 85)');
  }
 }
});
test('alert rendering for both original models and hidden controls (isolated browser fixture)',async({page})=>{
 test.skip(!latest.rolling,'requires actual rolling schema');
 const fixture=structuredClone(latest);
 for(const p of fixture.rolling.frozen_preview.rows)p.alert=(p.model==='hybrid'&&p.horizon===24)||(p.model==='lightgbm'&&p.horizon===48)||(p.model==='ablation'&&p.horizon===72);
 if(fixture.rolling.published_rows)fixture.rolling.published_rows=fixture.rolling.frozen_preview.rows;
 const payload=JSON.stringify(fixture),manifest=structuredClone(m);
 manifest.checksums[m.latest]=createHash('sha256').update(payload).digest('hex');
 await page.route('**/data/manifest.json',route=>route.fulfill({json:manifest}));
 await page.route('**/data/'+m.latest,route=>route.fulfill({body:payload,contentType:'application/json'}));
 await page.goto('./');await expect(page.getByRole('heading',{name:'Pronóstico futuro actualizado'})).toBeVisible();
 for(const [h,name] of [[24,'ATQCE'],[48,'LightGBM']] as const){
  const card=page.locator('.rolling article[data-horizon="'+h+'"]');
  await expect(card).toHaveClass(/forecast-card-alert/);
  await expect(card).toHaveCSS('border-top-color','rgb(248, 113, 113)');
  await expect(card.locator('.forecast-status')).toContainText(name);
  await expect(card.locator('[data-model-alert="true"]')).toHaveCount(1);
 }
 const card=page.locator('.rolling article[data-horizon="72"]');
 await expect(card.locator('.forecast-status')).toHaveAttribute('data-alert','false');
 await expect(card).not.toHaveClass(/forecast-card-alert/);
});
test('performance directions and neutral metadata',async({page})=>{
 await page.goto('./');await page.getByRole('button',{name:'Desempeño'}).click();
 await expect(page.locator('th').filter({hasText:/^Brier/}).locator('[data-direction="down"]').first()).toBeVisible();
 await expect(page.locator('th').filter({hasText:/^Precision/}).locator('[data-direction="up"]').first()).toBeVisible();
 await expect(page.locator('th').filter({hasText:/^FP/}).locator('[data-direction="down"]').first()).toBeVisible();
 await expect(page.locator('th').filter({hasText:/^Status$/}).locator('.metric-direction')).toHaveCount(0);
 await expect(page.getByText('Mayor es mejor',{exact:false}).first()).toBeVisible();
 await page.getByRole('button',{name:'Change language / Cambiar idioma'}).click();
 await expect(page.locator('[data-direction="down"]').first()).toHaveAttribute('title','Lower is better');
});

test('full metric glossary and accumulated actual forecast rows',async({page})=>{await page.goto('./');await page.getByRole('button',{name:'Desempeño'}).click();await expect(page.getByRole('table',{name:'Desempeño acumulado publicado'})).toBeVisible();await page.getByText('Glosario de indicadores y columnas',{exact:false}).click();await expect(page.getByText('AP — Precisión promedio',{exact:false})).toBeVisible();await expect(page.locator('abbr[title*="Media de (p − y)²"]').first()).toBeVisible();await page.getByRole('button',{name:'Historial'}).click();await expect(page.getByRole('table',{name:'Historial acumulado de pronósticos'})).toBeVisible();await expect(page.locator('abbr[title*="Momento real de almacenamiento"]')).toBeVisible();});

test('consolidated descriptive comparison preserves historical counts and version display',async({page})=>{await page.goto('./');await page.getByRole('button',{name:'Desempeño'}).click();const t=page.getByRole('table',{name:'Comparación histórica consolidada'});await expect(t).toBeVisible();await expect(t.locator('tbody tr')).toHaveCount(6);await expect(t.locator('th').filter({hasText:'Warm-up'})).toBeVisible();await expect(page.getByRole('table',{name:'Desempeño por versión'})).toBeVisible();});
