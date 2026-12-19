const { chromium } = require('playwright');
(async()=>{
 const floor=process.argv[2]||'ground', w=+(process.argv[3]||1400), h=+(process.argv[4]||1100), extra=process.argv[5]||'';
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:w,height:h}});
 p.on('console',m=>console.log('console:',m.text())); p.on('pageerror',e=>console.log('err:',e.message));
 await p.goto(`http://localhost:8765/scene.html?floor=${floor}&w=${w}&h=${h}${extra}`);
 await p.waitForFunction('window.__done',{timeout:120000});
 const out=await p.evaluate('window.__out');
 require('fs').writeFileSync(`${__dirname}/${floor}.json`,JSON.stringify(out));
 const data=await p.evaluate(()=>document.querySelector('canvas').toDataURL('image/jpeg',0.82));
 require('fs').writeFileSync(`${__dirname}/${floor}.jpg`,Buffer.from(data.split(',')[1],'base64'));
 await b.close();})();
