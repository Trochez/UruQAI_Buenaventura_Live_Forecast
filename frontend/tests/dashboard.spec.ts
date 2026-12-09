import {test,expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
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
