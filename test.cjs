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
 await click('Save & connect');await p.waitForSelector('#message:text("verified")');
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
 await p.selectOption('#serverplain','ABCD');await p.fill('#plcpulseMs','100');await p.check('#armed');
 await click('Save & connect');await p.waitForFunction(()=>Object.keys(writable).length===21);
 await click('Close');await click('Values');
 const field=tag=>p.getByLabel(tag,{exact:true});
 await field('NO_MAX_VALUE_A-1').click();await p.fill('#entry','22.75');await click('Confirm write');
 await p.waitForSelector('#sendResult:text("verified")');await click('Close');
 await p.waitForFunction(()=>feed['NO_MAX_VALUE_A-1']===22.75);
 await click('Overview');await click('Enter maintenance');await click('Confirm write');
 await p.waitForSelector('#sendResult:text("verified")');await click('Close');
 await click('Flow drift');await click('Validation mode');await click('Confirm write');
 await p.waitForSelector('#sendResult:text("verified")');await click('Close');
 await click('Start full drift cycle');await click('Confirm write');
 await p.waitForSelector('#sendResult:text("released")');await click('Close');
 await click('Overview');await click('Validation');await click('Low · N₂O 20–30%');await click('Confirm write');
 await p.waitForSelector('#sendResult:text("released")');await click('Close');
 await click('Overview');
 await click('Connections');await click('Stop polling');await p.waitForFunction(()=>!stamp);
 }
 await click('Close');
 assert.equal(await p.locator('#screen input').first().inputValue(),'—');
 assert.equal(await p.locator('#screen button:disabled').count(),1);
 await click('Values');assert.equal(await p.locator('#screen input:read-only').count(),12);
 await click('Validation');await click('Overview');await click('Flow drift');await click('Overview');
 assert.deepEqual(errors,[]);console.log('Browser checks passed')
 }finally{await browser.close()}
})()

