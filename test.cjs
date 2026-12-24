const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
 const p=await browser.newPage({viewport:{width:1300,height:820}});
 p.setDefaultTimeout(8000);
 const errors=[];p.on('pageerror',e=>{console.error(e);errors.push(e)});
 const click=t=>p.getByRole('button',{name:t,exact:true}).first().click();
 await p.goto(require('url').pathToFileURL(require('path').resolve('Analyser.html')).href);
 await click('Connections');assert.equal(await p.locator('#endpoints tr').count(),4);
 await click('Close');
 await p.goto(process.argv[2]||'http://127.0.0.1:8765');
 await p.waitForFunction(()=>generation>=0);
 await click('Connections');
 assert.equal(await p.locator('#endpoints tr').count(),4);
 await p.screenshot({path:require('path').join(require('os').tmpdir(),'k8-connections.png')});
 if(process.argv[2]){
 await p.locator('#analyserenabled').check();await p.fill('#analyserip','127.0.0.1');
 await p.fill('#analyserport',process.argv[3]);
 await click('Save & connect');await p.waitForSelector('#analyserstatus:text("Set float order")');
 await p.selectOption('#analyserplain','ABCD');
 await click('Save & connect');await p.waitForFunction(()=>feed['Analyser/N2O_VALUE']===11.25);
 await click('Close');assert.equal(await p.locator('#screen input').first().inputValue(),'11.25');
 assert.deepEqual(await p.locator('#screen input').evaluateAll(els=>els.map(e=>e.value)),['11.25','13.25','15.25','—']);
 assert.equal(await p.getByText('WNA-4 history').count(),0);
 await click('Connections');
 await p.check('#plcenabled');await p.fill('#plcip','127.0.0.1');await p.fill('#plcport',process.argv[6]);
 await p.locator('#serverenabled').check();await p.fill('#serverport',process.argv[4]);
 await p.check('#flowenabled');await p.fill('#flowip','127.0.0.1');await p.fill('#flowport',process.argv[5]);
 await p.selectOption('#flowplain','ABCD');await p.fill('#flowpulseMs','50');
 await p.selectOption('#serverplain','ABCD');await p.fill('#plcpulseMs','100');
 await click('Save & connect');await p.waitForFunction(()=>writable.VALIDATION_MODE_BIT && writable.Maintaince_2 && !writable.ZERO_CAL_HMI);
 await click('Close');await click('Values');
 const field=tag=>p.getByLabel(tag,{exact:true});
 const input=field('NO_MAX_VALUE_A-1');
 await input.fill('22.75');await p.waitForTimeout(1200);assert.equal(await input.inputValue(),'22.75');
 await input.press('Enter');
 await p.waitForSelector('#sendResult:text("verified")');
 await p.waitForFunction(()=>feed['NO_MAX_VALUE_A-1']===22.75);
 await click('Overview');await click('Enter maintenance');
 await p.waitForSelector('#sendResult:text("verified")');
 await p.waitForFunction(()=>feed.Maintaince_2===true);
 await p.locator('#maintenanceAlert').waitFor();
 await p.waitForSelector('#connectionAlert[data-level=good]');
 await p.screenshot({path:require('path').join(require('os').tmpdir(),'wna4-active.png')});
 await p.route('**/state',route=>route.abort());
 await p.waitForSelector('#maintenanceAlert.uncertain');
 await p.waitForSelector('#connectionAlert[data-level=lost]');
 assert.ok(await p.locator('#screen button').isDisabled());
 await p.unroute('**/state');
 await p.waitForSelector('#maintenanceAlert:not(.uncertain)');
 await p.waitForSelector('#connectionAlert[data-level=good]');
 await click('Flow drift');assert.ok(await p.locator('#maintenanceAlert').isVisible());await click('Validation mode');
 await p.waitForSelector('#sendResult:text("verified")');
 await click('Start full drift cycle');
 await p.waitForSelector('#sendResult:text("released")');
 await click('Measure mode');
 await p.waitForFunction(()=>feed.Stack_Flow_Measure_Mode && feed.Stack_Flow_Meter_Validation_Bit===false);
 assert.ok(await p.getByRole('button',{name:'Start full drift cycle'}).isDisabled());
 await click('Overview');await click('Validation');
 await click('Validation mode');
 await p.waitForFunction(()=>feed.VALIDATION_MODE_BIT && writable.ZERO_CAL_HMI);
 await click('Low · N₂O 20–30%');
 await p.waitForSelector('#sendResult:text("released")');
 await click('Measure mode');
 await p.waitForFunction(()=>feed.VALIDATION_MODE_BIT===false && !writable.ZERO_CAL_HMI);
 await click('Overview');
 assert.equal(await p.locator('#change').count(),0);
 await click('Connections');
 assert.equal(await p.locator('#armed').count(),0);
 }
 await click('Close');
 await click('Collapse navigation');await click('Expand navigation');
 await click('Values');
 if(process.argv[2])assert.equal(await p.locator('#screen input:read-only').count(),0);
 for(const [button,banner] of [['Validation','WNA-4 STACK ANALYSER'],['Overview','WNA-4 STACK ANALYSER & FLOW'],['Flow drift','Flow meter drift'],['Values','AT WNA-4 ANALYSER VALUES']]){
   await click(button);
   assert.equal(await p.locator('#pageTitle').textContent(),'SUPPLY OF GAS ANALYSER FOR THE MEASUREMENT OF N2O, NO, & STACK FLOW');
   assert.equal(await p.locator('#heading').textContent(),banner);
 }
 await click('Overview');
 assert.deepEqual(errors,[]);console.log('Browser checks passed')
 }finally{await browser.close()}
})()

