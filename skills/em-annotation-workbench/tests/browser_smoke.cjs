// Optional UI smoke test: node tests/browser_smoke.cjs <fresh demo batch directory>
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");

(async () => {
  const root = path.resolve(process.argv[2]);
  const browser = await chromium.launch({headless:true, channel:process.env.BROWSER_CHANNEL || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1120,height:760}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("request", r => {if(!/^(file|data|blob):/.test(r.url())) errors.push("External request");});
    const canvas = page.locator("#image");
    const click = id => page.locator("#"+id).click();
    const rate = v => page.locator("#decision").selectOption(v);
    const pick = async (x,y) => {
      const box = await canvas.boundingBox();
      await page.mouse.click(box.x+x*box.width,box.y+y*box.height);
    };
    const store = async (id, filename) => {
      const dest = path.join(root,filename);
      assert.ok(!fs.existsSync(dest));
      const download = page.waitForEvent("download",{timeout:5000});
      await click(id);
      await (await download).saveAs(dest);
      return dest;
    };
    const open = async i => {
      await page.goto(pathToFileURL(path.join(root,"packets","reader-"+i+".html")).href);
      await page.waitForFunction(()=>document.getElementById("status").textContent.includes("rated"));
    };
    await open(1);
    await click("submit");
    assert.match(await page.textContent("#note"),/Rate/);
    await pick(.4,.6);
    await click("undo");
    await pick(.5,.5);
    await page.selectOption("#mode","polygon");
    for(const p of [[.2,.2],[.45,.28],[.4,.6]]) await pick(...p);
    await click("finish"); await rate("present");
    const backup = await store("save","checkpoint.json");
    await page.reload(); await page.setInputFiles("#resume",backup);
    await page.waitForFunction(()=>document.querySelector("#pos").textContent.includes("2 of 3"));
    await rate("absent");await click("next");await rate("uncertain");
    const result=JSON.parse(fs.readFileSync(await store("submit","one.json"),"utf8"));
    assert.deepEqual(result.answers[0].marks.map(m=>m.kind),["point","polygon"]);
    const [x,y]=result.answers[0].marks[0].points[0];
    assert.ok(Math.abs(x-160)<=1 && Math.abs(y-120)<=1);
    await open(2);await page.setInputFiles("#resume",backup);
    await page.waitForFunction(()=>document.querySelector("#note").textContent.includes("different packet"));
    for(let i=0;i<3;i++){await rate("absent");if(i<2)await click("next");}
    await store("submit","two.json");
    assert.deepEqual(errors,[]);
    console.log("PASS: native coordinates, polygon, undo, resume, reader isolation and offline export");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
