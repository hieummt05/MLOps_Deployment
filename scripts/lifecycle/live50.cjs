// Run on the demo only; writes synthetic predictions. JWT via stdin.
const { chromium } = require("../../frontend/node_modules/playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
async function test() {
  const token = fs.readFileSync(0, "utf8").trim();
  assert(token.length > 20);
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({baseURL:"http://127.0.0.1:18471", viewport:{width:1600,height:1000}});
    page.setDefaultTimeout(30000);
    await page.addInitScript(jwt=>{
      localStorage.setItem("token",jwt);
      localStorage.setItem("username","admin");
      localStorage.setItem("role","admin");
    },token);
    const cfg=await page.request.get("/api/system/config",{headers:{Authorization:"Bearer "+token}});
    assert(cfg.ok());
    const mode=(await cfg.json()).apply_mode;
    console.log("Global mode",mode);
    assert.equal(mode,"auto","Enable Auto Apply under Global View first");
    await page.goto("/",{waitUntil:"domcontentloaded"});
    for(const [text,path] of [["App is so bad",["basic"]],["Too many ads.",["basic","vip"]]]) {
      await page.getByPlaceholder("Enter feedback for emotion analysis...").fill(text);
      const pending=page.waitForResponse(r=>r.url().includes("/api/predict?"));
      await page.getByRole("button",{name:/^Extract$/i}).click();
      const res=await pending;
      assert.equal(res.status(),200);
      const row=await res.json();
      console.log(text,row.emotion,row.routing,row.model_version);
      assert.equal(row.model_version,"single-50k-v1");
      assert.equal(row.routing.threshold,0.95);
      assert.equal(row.routing.basic_score>=0.95,path.length===1);
      assert.deepEqual(row.routing.attempted_tiers,path);
      assert.equal(row.routing.final_tier,path.at(-1));
      assert.deepEqual(row.emotion_labels,[row.emotion]);
      await page.getByText("Served by: "+path.at(-1),{exact:true}).waitFor();
      await page.getByText(/Basic score: .*Threshold: 0.95/).waitFor();
    }
    await page.goto("/analyze",{waitUntil:"domcontentloaded"});
    await page.getByRole("button",{name:/^Auto Routing$/i}).click();
    await page.locator("#csv-upload").setInputFiles(__dirname+"/demo50.csv");
    const pending=page.waitForResponse(r=>r.url().includes("/api/analyze-csv"));
    await page.getByRole("button",{name:/Analyze Dataset/i}).click();
    const res=await pending;
    assert.equal(res.status(),200);
    const b=await res.json();
    console.log("Bulk",b.processed,b.tier_distribution);
    assert.equal(b.processed,6);
    assert.equal(b.results.length,6);
    assert.deepEqual(b.results.map(r=>r.tier),["basic","pro","vip","basic","pro","vip"]);
    for(const row of b.results){
      assert.equal(row.model_version,"single-50k-v1");
      assert.deepEqual(row.emotion_labels,[row.emotion]);
      assert.deepEqual(row.routing.attempted_tiers,[row.tier]);
      assert.equal(row.routing.router_version,"bulk-single-50k-v1");
    }
    await page.getByRole("button",{name:/Download CSV/i}).waitFor();
    console.log("Verified both screens");
  } finally {await browser.close();}
}
test().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1});
