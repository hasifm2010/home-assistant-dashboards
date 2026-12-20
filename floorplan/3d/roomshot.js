// node roomshot.js <floor> <room> : renders night+lit close-ups of one room into rooms/
const { chromium } = require('playwright'); const fs = require('fs');
(async()=>{
 const [floor, room] = process.argv.slice(2), w = 960, h = 720;
 const b = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 fs.mkdirSync(`${__dirname}/rooms`, {recursive: true});
 for (const mode of (process.env.MODES || 'lit').split(',')) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  p.on('pageerror', e => console.log('err:', e.message));
  await p.goto(`http://localhost:8765/scene.html?floor=${floor}&room=${room}&w=${w}&h=${h}&mode=${mode}&yaw=14&pitch=52`);
  await p.waitForFunction('window.__done', {timeout: 180000});
  const out = await p.evaluate('window.__out');
  fs.writeFileSync(`${__dirname}/rooms/${room}.json`, JSON.stringify(out.room));
  const data = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/webp', 0.72));
  fs.writeFileSync(`${__dirname}/rooms/${room}-${mode}.webp`, Buffer.from(data.split(',')[1], 'base64'));
  await p.close();
 }
 await b.close();})();
