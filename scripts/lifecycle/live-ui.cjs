// Authenticated Playwright check against a loopback port-forward.
// Read a test user's JWT from stdin. Never persist browser state or traces.
const {chromium} = require("../../frontend/node_modules/playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const action = process.argv[2] || "inspect";
const target = process.argv[3];
async function check() {
  assert(["inspect","train","promote","rollback"].includes(action));
  const token = fs.readFileSync(0,"utf8").trim();
  assert(token.length>20,"Supply an active admin session on stdin");
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({baseURL:"http://127.0.0.1:18471",viewport:{width:1600,height:1000}});
    page.setDefaultTimeout(45000);
    await page.addInitScript(jwt=>{
      localStorage.setItem("token",jwt);
      localStorage.setItem("username","admin");
      localStorage.setItem("role","admin");
    },token);
    const workspace=async()=>page.locator("select").filter({has:page.locator("option",{hasText:"Select Workspace"})}).first().selectOption("1");
    const visit=async name=>{
      await page.goto("/admin/"+name,{waitUntil:"domcontentloaded"});
      await workspace();
    };
    await visit("training");
    await page.getByText("15K + 100 labeled synthetic reviews").waitFor();
    await page.getByText("Airflow (Training)",{exact:true}).first().waitFor();
    console.log("Live: batch + Airflow history visible");
    if(action==="train"){
      const sent=page.waitForResponse(r=>r.url().includes("/api/train?"));
      await page.getByRole("button",{name:/Trigger Training/i}).click();
      const response=await sent;
      assert.equal(response.status(),200);
      const queued=await response.json();
      assert.equal(queued.status,"queued");
      console.log("Training request",queued.message);
      return;
    }
    await visit("registry");
    await page.getByText("Production",{exact:true}).first().waitFor();
    const versions=await page.locator("tbody").first().locator("tr").allInnerTexts();
    console.log("Live versions:",versions.map(x=>x.replace(/\s+/g," ").slice(0,160)));
    if(action==="inspect") return;
    assert(/^\d+$/.test(target));
    const row=page.locator("tr").filter({hasText:"v"+target+" · Basic-Emotion-15k-Demo"});
    const button=row.getByRole("button",{name:action==="rollback"?"Rollback":"Promote",exact:true});
    await button.waitFor();
    page.once("dialog",d=>d.message().includes("to v"+target+"?")?d.accept():d.dismiss());
    const sent=page.waitForResponse(r=>r.url().includes("/api/deploy-model?"));
    await button.click();
    const response=await sent;
    assert.equal(response.status(),200);
    const result=await response.json();
    assert.equal(result.status,"queued");
    assert.equal(result.version,target);
    console.log("Release queued",result.id);
  } finally {await browser.close()}
}
check().catch(err=>{console.error(err.message.slice(0,500));process.exitCode=1});
