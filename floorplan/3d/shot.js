const { chromium } = require('playwright');
(async()=>{
 const floor=process.argv[2]||'ground', w=+(process.argv[3]||1400), h=+(process.argv[4]||1100), extra=process.argv[5]||'', mode=process.argv[6]||'day';
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:w,height:h}});
 p.on('pageerror',e=>console.log('err:',e.message));
 await p.goto(`http://localhost:8765/scene.html?floor=${floor}&w=${w}&h=${h}&mode=${mode}${extra}`);
 await p.waitForFunction('window.__done',{timeout:180000});
 const out=await p.evaluate('window.__out');
 const fs=require('fs'), name=mode==='day'?floor:`${floor}-${mode}`;
 fs.writeFileSync(`${__dirname}/${floor}.json`,JSON.stringify(out));
 const fmt=mode==='day'?['image/jpeg','jpg']:['image/webp','webp'];
 const data=await p.evaluate(f=>document.querySelector('canvas').toDataURL(f,0.8),fmt[0]);
 fs.writeFileSync(`${__dirname}/${name}.${fmt[1]}`,Buffer.from(data.split(',')[1],'base64'));
 await b.close();})();
