const {chromium}=require('playwright'), path=require('node:path'),fs=require('node:fs'), {pathToFileURL}=require('node:url'), assert=require('node:assert/strict')
const preview=process.argv.includes('--preview'),shot=process.argv.includes('--shot')
const paths=pathToFileURL(path.resolve(__dirname,'../index.html')).href
;(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try {
 const faults=[];
 for(const width of [1440,390,820]){
   const page=await browser.newPage({viewport:{width,height:width===390?850:990},offline:true})
   page.on('pageerror',e=>faults.push(e.message))
   page.on('requestfailed',r=>faults.push('Request failed '+r.url()))
   async function inspect(name){
    await page.waitForTimeout(90)
    let r=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth,document.querySelector('h1')?.textContent])
    if(r[0]>r[1]+1||!r[2])faults.push({width,name,r})
    if(shot)await page.screenshot({path:path.resolve(__dirname,'review-'+width+'-'+name+'.png')})
   }
   await page.goto(paths);await inspect('home')
   await page.locator('#fast button').first().click({timeout:1000})
   assert((await page.innerText('#reason')).includes('出口'))
   await page.locator('.hero a').click();await inspect('first')
   await page.locator('#search').click();await page.fill('#query','断面');assert(await page.locator('#hits a').count()>5);await page.keyboard.press('Escape')
   await page.click('#theme');await page.goto(paths+'#ch4/lab');await inspect('lab')
   await page.locator('.lab .choices button').last().click()
   assert((await page.innerText('.lab .result')).includes('S07'))
   await page.click('#theme')
   if(preview) {await page.close(); continue}
   await page.goto(paths+'#ch13/lab');await inspect('ask')
   assert((await page.innerText('.result')).includes('8,416'))
   await page.fill('.lab input','2025-12-18 S01 出口车次');await page.click('.controls form button');assert((await page.innerText('.result')).includes('6,031'))
   await page.goto(paths+'#ch14/lab');await inspect('report')
   assert((await page.innerText('.result')).includes('2,660'))
   await page.locator('.choices button').last().click()
   assert((await page.innerText('.result')).includes('3,299'))
   await page.goto(paths+'#ch1/quiz');await inspect('answers')
   await page.click('[data-expand]');assert.equal(await page.locator('.test[open]').count(),6)
   await page.click('#done');await page.reload();assert((await page.innerText('#done')).includes('撤销'))
   await page.goto(paths+'#home');await page.waitForSelector('.headline');assert.equal(await page.getAttribute('progress','value'),'1')
   for (const k of ['files','labs','refs','help','docs','guide','sql','print']){
    await page.goto(paths+'#'+k);await inspect(k)
    const hrefs=await page.locator('a').evaluateAll(aa=>aa.map(a=>a.getAttribute('href')).filter(u=>u&&!/^(#|https?:)/.test(u)))
    for(const u of hrefs)if(!fs.existsSync(path.resolve(__dirname,'../'+decodeURI(u.split('#')[0]))))faults.push('bad link '+u)
   }
   assert.equal(await page.locator('article').count(),14)
   assert.equal(await page.locator('details.test').count(),84)
   assert.equal(await page.locator('.lab .result strong').count(),14)
   const rawText=await page.innerText('.single')
   assert(!rawText.includes('{{LAB}}') && !rawText.includes('**'))
   let state=await page.evaluate(()=>{
    let texts=[]
    for(const lab of document.querySelectorAll('.lab')){
     for(const b of lab.querySelectorAll('.choices button,.nodeRow button'))b.click()
     for(const s of lab.querySelectorAll('select')){s.selectedIndex=s.options.length-1;s.dispatchEvent(new Event('change',{bubbles:true}))}
     texts.push(lab.querySelector('.result strong').innerText)
     lab.querySelector('.labhead button').click()
    }
    return texts
   })
   console.log('width',width,state.join(' · '))
   await page.goto(pathToFileURL(path.resolve(__dirname,'../project/report.html')).href);await inspect('graduation')
   await page.close()
 }
 console.log('Browser errors:',JSON.stringify(faults));assert.equal(faults.length,0)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
