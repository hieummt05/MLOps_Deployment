import { test, expect } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const endpoint = url.pathname;
    if (endpoint === "/api/export/report/1") {
      await route.fulfill({
        contentType: "text/html",
        body: "<h1>Fixture report</h1>",
      });
      return;
    }
    if (endpoint.startsWith("/api/export/")) {
      await route.fulfill({
        contentType: "text/csv",
        body: "text,emotion\nfixture,joy",
      });
      return;
    }
    let data: unknown = [];
    if (endpoint === "/api/login")
      data = {
        access_token: "browser-test-token",
        role: "admin",
        username: "admin",
        token_type: "bearer",
      };
    if (endpoint === "/api/projects")
      data = [
        {
          id: 1,
          uuid: "one",
          name: "Test workspace",
          description: "Fixture",
          api_key: "fixture-key",
          monitor_strategy: "crawler",
          apply_mode: "manual",
          model_key: "basic",
        },
      ];
    if (endpoint === "/api/projects/1")
      data = {
        id: 1,
        uuid: "one",
        name: "Test workspace",
        api_key: "fixture-key",
        monitor_strategy: "crawler",
        apply_mode: "manual",
        model_key: "basic",
      };
    if (endpoint === "/api/connectors/source") data = {strategy:"crawler",epoch:"a",platform:"Google Play",app_id:"test.app"};
    if (endpoint === "/api/stats")
      data = { total_predictions: 1, accuracy: null, drift_score: null };
    if (endpoint === "/api/system/config")
      data = { current_model_key: "basic", apply_mode: "manual" };
    if (endpoint === "/api/predict")
      data = {
        emotion: "joy",
        confidence: 0.95,
        model_info: { version: "7" },
      };
    if (endpoint === "/api/monthly-analytics")
      data = [{ date: "2026-01-01", joy: 1, anger: 0, no_emotion: 0 }];
    await route.fulfill({ json: data });
  });
});

test("login and predict", async ({ page }, testInfo) => {
  await page.goto("/login");
  await page.locator('input[type="text"]').fill("admin");
  await page.locator('input[type="password"]').fill("test-password");
  await page.locator('button[type="submit"]').click();
  await expect(
    page.getByRole("heading", { name: "Universal Hub" }),
  ).toBeVisible();
  await page
    .getByPlaceholder("Enter feedback for emotion analysis...")
    .fill("I love this app");
  const prediction = page.waitForResponse("**/api/predict?*");
  await page.getByRole("button", { name: "Extract", exact: true }).click();
  const predictResponse = await prediction;
  expect(new URL(predictResponse.url()).searchParams.has("model_version")).toBe(false);
  await expect(page.getByText("joy", {exact: true}).first()).toBeVisible();
  await expect(page.getByText("Chưa có dữ liệu").first()).toBeVisible();
  await page.screenshot({
    path: testInfo.outputPath("prediction.png"),
    fullPage: true,
  });
});

test("workspace creation modal and navigation", async ({
  page,
  isMobile,
}, testInfo) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  await page.goto("/");
  await page
    .getByRole("button", { name: "New Workspace", exact: true })
    .click();
  const modal = page.locator("div.fixed.inset-0").filter({
    has: page.getByRole("heading", { name: "New Workspace", exact: true }),
  });
  await expect(modal.getByPlaceholder("e.g. Spotify Main")).toBeVisible();
  await modal.locator("button").first().click();
  await expect(modal).toHaveCount(0);
  await page.getByRole("heading", { name: "Test workspace" }).click();
  await expect(
    page.getByRole("heading", { name: "Test workspace" }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Human-in-the-Loop Audit" }),
  ).toBeVisible();
  await expect(page.locator('[class~="h-[350px]"]').first()).toHaveCSS(
    "height",
    "350px",
  );
  await page.screenshot({
    path: testInfo.outputPath("workspace.png"),
    fullPage: true,
  });
});

test("workspace CSV and HTML report downloads", async ({ page, isMobile }) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
    localStorage.setItem(
      "activeProject",
      JSON.stringify({
        id: 1,
        uuid: "one",
        name: "Test workspace",
        monitor_strategy: "crawler",
        apply_mode: "manual",
        model_key: "basic",
      }),
    );
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Human-in-the-Loop Audit" }),
  ).toBeVisible();
  await expect(page.locator('[class~="h-[350px]"]').first()).toHaveCSS(
    "height",
    "350px",
  );
  const csv = page.waitForEvent("download");
  const exportRequest = page.waitForRequest("**/api/export/excel/1?*");
  await page.getByRole("button", { name: "CSV", exact: true }).click();
  expect(new URL((await exportRequest).url()).searchParams.get("scope")).toBe("monitoring");
  expect((await csv).suggestedFilename()).toBe(
    "Project_Test workspace_Logs.csv",
  );
  const report = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download Report", exact: true })
    .click();
  expect((await report).suggestedFilename()).toBe(
    "SaaS_Report_Test workspace.html",
  );
});

test("saved workspace renders chart sizing and audit on both viewports", async ({
  page,
}, testInfo) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
    localStorage.setItem(
      "activeProject",
      JSON.stringify({
        id: 1,
        uuid: "one",
        name: "Test workspace",
        monitor_strategy: "crawler",
        apply_mode: "manual",
        model_key: "basic",
      }),
    );
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Test workspace" }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Human-in-the-Loop Audit" }),
  ).toBeVisible();
  await expect(page.locator('[class~="h-[350px]"]').first()).toHaveCSS(
    "height",
    "350px",
  );
  await page.screenshot({
    path: testInfo.outputPath("workspace.png"),
    fullPage: true,
  });
});

test("CSV page renders upload controls and history renders empty state", async ({
  page,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  await page.goto("/analyze");
  await expect(page.locator('input[type="file"]')).toBeAttached();
  await expect(page.getByRole("button", { name: /^auto routing$/i })).toHaveAttribute(
    "aria-pressed", "true",
  );
  await expect(page.getByRole("button", { name: /^auto apply$/i })).toHaveCount(0);
  await page.getByRole("button", { name: /^manual$/i }).click();
  await expect(page.locator("form select option")).toHaveText(["Basic", "Pro", "VIP"]);
  await page.goto("/history");
  await expect(
    page.getByRole("heading", { name: "Intelligence Logs" }),
  ).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(0);
});

test("CSV loading and error state stay local to the feature", async ({
  page,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  let finish!: () => void;
  const pending = new Promise<void>((resolve) => {
    finish = resolve;
  });
  await page.route("**/api/analyze-csv?*", async (route) => {
    await pending;
    await route.fulfill({
      status: 422,
      json: { detail: "Fixture invalid CSV" },
    });
  });
  await page.goto("/analyze");
  await page.locator('input[type="file"]').setInputFiles({
    name: "fixture.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("text\nhello"),
  });
  const request = page.waitForRequest("**/api/analyze-csv?*");
  const submit = page.getByRole("button", {
    name: "Analyze Dataset",
    exact: true,
  });
  await submit.click();
  await request;
  await expect(submit).toBeDisabled();
  expect(new URL((await request).url()).searchParams.get("project_id")).toBe("0");
  finish();
  await expect(page.locator("main").getByRole("alert")).toContainText("Fixture invalid CSV");
  await expect(submit).toBeEnabled();
});

test("bulk displays eight emotion counters and one label per row", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  await page.addInitScript(()=>localStorage.setItem("activeProjectId","1"));
  const summary = { joy: 0, fear: 0, disgust: 0, surprise: 0, contempt: 0,
    anger: 1, sadness: 0, no_emotion: 0 };
  await page.route("**/api/analyze-csv?*", route => route.fulfill({json: {
    summary, total: 1, processed: 1, apply_mode: "router",
    tier_distribution: {basic: 1},
    results: [{id: 1, text: "App is so bad", tier: "basic", emotion: "anger",
      model_version: "single-15k-v1", escalations: 0, status: "ok"}],
  }}));
  await page.goto("/analyze");
  await page.locator('input[type="file"]').setInputFiles({
    name: "fixture.csv", mimeType: "text/csv", buffer: Buffer.from("text\nApp is so bad"),
  });
  const batch = page.waitForRequest("**/api/analyze-csv?*");
  await expect(page.getByText(/Save to: Test workspace/)).toBeVisible();
  await page.getByRole("button", {name: "Analyze Dataset", exact: true}).click();
  expect(new URL((await batch).url()).searchParams.get("project_id")).toBe("1");
  await expect(page.locator("tbody")).toContainText("anger");
  for (const emotion of Object.keys(summary)) {
    await expect(page.getByText(emotion.replace("_", " "), {exact: true}).first()).toBeVisible();
  }
  await expect(page.getByText(/^(negative|positive|neutral)$/i)).toHaveCount(0);
});

test("Model Hub links and dual classification history", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  await page.goto("/admin/registry");
  for (const [name, href] of [
    ["Evidently", "https://mlops-demo.tail054908.ts.net:31005/"],
    ["CI/CD Actions", "https://github.com/hieummt05/MLOps_Deployment/actions"],
    ["MLflow UI", "https://mlops-demo.tail054908.ts.net:31002/"],
  ]) {
    await expect(page.getByRole("link", {name, exact: true})).toHaveAttribute("href", href);
  }
  await page.route("**/api/user-history*", route => route.fulfill({json: [
    {id:"a", text:"New", sentiment:"positive", emotion:"joy", confidence:0.9},
    {id:"b", text:"Old", sentiment:"neutral", emotion:null, confidence:0},
    {id:"c", text:"Reviewed", sentiment:"neutral", sentiment_corrected:"negative", emotion_corrected:"anger"},
  ]}));
  await page.goto("/history");
  const rows = page.locator("tbody tr");
  await expect(rows).toHaveCount(3);
  await expect(rows.nth(0)).toContainText("positive");
  await expect(rows.nth(0)).toContainText("joy");
  await expect(rows.nth(1)).toContainText("—");
  await expect(rows.nth(1)).toContainText("0.0%");
  const filter = page.getByLabel("Filter logs and CSV");
  await expect(filter.locator('optgroup[label="Emotion"] option')).toHaveCount(8);
  await filter.selectOption("anger");
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("negative");
  await filter.selectOption("positive");
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("joy");
});

test("registry follows a global Pro release without refresh", async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("token","browser-test-token");
    localStorage.setItem("role","admin");
    localStorage.setItem("username","admin");
  });
  let stage="idle";
  await page.route("**/api/models",route=>route.fulfill({json:[
    {name:"Emotion-50K-pro",version:"2",current_stage:stage==="done"?"Production":"Candidate"},
    {name:"Emotion-50K-pro",version:"1",current_stage:stage==="done"?"Rollback":"Production"}
  ]}));
  await page.route("**/api/github/runs",route=>route.fulfill({json:stage==="idle"?[]:[
    {id:"only",name:"PRO v1 → v2",status:stage==="done"?"success":"building",path:"basic_release.yml"}
  ]}));
  await page.route("**/api/deploy-model?*",route=>{
    expect(new URL(route.request().url()).searchParams.get("model_name")).toBe("Emotion-50K-pro");
    stage="started";
    return route.fulfill({json:{status:"queued"}});
  });
  await page.goto("/admin/registry");
  await page.getByRole("button",{name:"pro",exact:true}).click();
  page.on("dialog",dialog=>dialog.accept());
  await page.getByRole("button",{name:"Promote"}).click();
  await expect(page.getByText("building",{exact:true})).toBeVisible();
  stage="done";
  await expect(page.getByRole("button",{name:"Rollback"})).toBeEnabled({timeout:6500});
  await expect(page.locator("tr").filter({hasText:"v2 ·"})).toContainText("Production");
});

test("registry warns during the first five minutes and surfaces early release failures", async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("token","browser-test-token");
    localStorage.setItem("role","admin");
    localStorage.setItem("username","admin");
  });
  let status = "queued";
  const created_at = new Date(Date.now() - 30000).toISOString();
  await page.route("**/api/models", route => route.fulfill({json:[
    {name:"Emotion-50K-basic",version:"7",current_stage:"Candidate"},
    {name:"Emotion-50K-basic",version:"1",current_stage:"Production"},
  ]}));
  await page.route("**/api/github/runs", route => route.fulfill({json:[
    {id:"release7",name:"BASIC v1 → v7",status,created_at,path:"basic_release.yml"},
  ]}));
  await page.goto("/admin/registry");
  const warning = page.getByRole("region", { name: "Release warning" }).getByRole("alert");
  await expect(warning).toContainText("Release queued");
  await expect(page.getByRole("link",{name:"Reconcile model releases"})).toBeVisible();
  await expect(page.getByRole("button",{name:"Promote"})).toBeDisabled();
  status = "failed";
  await expect(warning).toContainText("Release failed", { timeout: 6500 });
  await expect(page.getByRole("button",{name:"Promote"})).toBeEnabled();
});

test("Training Management links to the private Airflow UI", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
  await page.goto("/admin/training");
  const link = page.getByRole("link", {name: "Airflow UI"});
  await expect(link).toHaveAttribute("href", "https://mlops-demo.tail054908.ts.net:31006/");
  await expect(link).toHaveAttribute("target", "_blank");
  await expect(page.getByRole("button", {name: /trigger training/i})).toBeVisible();
});

test("URL workspace takes precedence; legacy storage never keeps credentials", async ({page})=>{
  await page.goto("/login");
  await expect(page.locator('input[type="password"]')).toBeVisible();
  await page.evaluate(() => Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",
    activeProject:JSON.stringify({id:1,api_key:"old-key"})}));
  await page.route("**/api/projects/5", route=>route.fulfill({json:{
    id:5,name:"Verified five",api_key:"fixture-five",monitor_strategy:"crawler"}}));
  const read = page.waitForRequest(r=>r.url().includes("/api/connectors?project_id=5"));
  await page.goto("/admin/connectors?id=5");
  await read;
  await expect(page.getByText("Automation Hub",{exact:true})).toBeVisible();
  expect(await page.evaluate(()=>[localStorage.activeProjectId,localStorage.getItem("activeProject"),
    JSON.stringify(localStorage).includes("fixture-five")])).toEqual(["5",null,false]);
  await page.route("**/api/projects/6",route=>route.fulfill({status:403,json:{detail:"Access denied"}}));
  await page.goto("/admin/connectors?id=6");
  await expect(page.getByText(/Access denied/)).toBeVisible();
  await expect(page.getByText("Register App")).toHaveCount(0);
});

test("responsive pages fit the viewport",async ({page,isMobile})=>{
  test.setTimeout(120000);
  await page.addInitScript(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"qa12_1234567890abcdef"}));
  await page.route("**/api/projects/1", route=>route.fulfill({json:{
    id:1,name:"qa12_1234567890abcdef_0_renamed",monitor_strategy:"crawler",
    apply_mode:"manual",model_key:"basic"
  }}));
  const sizes=isMobile?[[360,800],[390,844],[768,1024]]:[[1366,768],[1440,900],[1920,1080]];
  const overflow:string[]=[];
  for (const path of ["/","/analyze","/compare","/history","/admin/training","/admin/registry","/admin/connectors?id=1","/"]) {
    await page.goto(path);
    await expect(page.locator("main h1,main h2").first()).toBeVisible();
    for(const [width,height] of sizes){
      await page.setViewportSize({width,height});
      const problem=await page.evaluate(async ()=>{
        await new Promise(requestAnimationFrame);
        await new Promise(requestAnimationFrame);
        if(document.documentElement.scrollWidth<=innerWidth+1)return "";
        return Array.from(document.querySelectorAll("body *")).filter(el=>el.getBoundingClientRect().right>innerWidth+1)
          .slice(0,3).map(el=>el.tagName+"."+el.className).join(",")||"overflow";
      });
      if(problem)overflow.push(path+" "+width+" "+problem);
    }
  }
  expect(overflow).toEqual([]);
});

test("logout clears both tabs and account B cannot inherit A's project",async ({page,context,isMobile})=>{
  await page.goto("/login");
  await expect(page.locator('input[type="password"]')).toBeVisible();
  await page.evaluate(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",
    activeProject:JSON.stringify({id:1,api_key:"secret"})}));
  await page.goto("/");
  await expect(page.getByText("Human-in-the-Loop Audit")).toBeVisible();
  const other=await context.newPage();
  await other.route("**/api/**",r=>r.fulfill({json:[]}));
  await other.route("**/api/projects/1",r=>r.fulfill({json:{id:1,name:"Test workspace"}}));
  await other.goto("/history");
  await expect(other.getByRole("heading",{name:"Intelligence Logs"})).toBeVisible();
  if(isMobile) await page.getByRole("button",{name:"Toggle menu"}).click();
  await page.getByRole("button",{name:"Log out"}).click();
  await expect(page).toHaveURL(/login/);
  await expect(other).toHaveURL(/login/);
  await other.close();
  expect(await page.evaluate(()=>Object.keys(localStorage).filter(k=>
    ["token","role","username","activeProjectId","activeProject"].includes(k)))).toEqual([]);
  await page.route("**/api/login",r=>r.fulfill({json:{access_token:"b",role:"user",username:"alice"}}));
  await page.route("**/api/projects",r=>r.fulfill({json:[]}));
  await page.locator('input[type="text"]').fill("alice");
  await page.locator('input[type="password"]').fill("fixture");
  await page.locator('button[type="submit"]').click();
  await expect(page.getByRole("heading",{name:"Universal Hub"})).toBeVisible();
  await expect(page.getByText("Test workspace")).toHaveCount(0);
  expect(await page.evaluate(()=>localStorage.getItem("activeProjectId"))).toBeNull();
});

test("HITL retains pending edits across pages in the active source",async ({page})=>{
  await page.addInitScript(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",activeProjectId:"1"}));
  await page.route("**/api/user-history?*",r=>{
    const params = new URL(r.request().url()).searchParams;
    const n=Number(params.get("page"));
    expect(params.get("scope")).toBe("monitoring");
    expect(params.get("project_id")).toBe("1");
    return r.fulfill({json:{page:n,page_size:50,total_pages:10,total:499,items:[
      {id:String(n),source_epoch:"a",text:"audit-row-"+n,emotion:"joy",timestamp:"2026-11-01"}
    ]}});
  });
  await page.goto("/");
  await page.getByRole("button",{name:/Confirm joy/i}).click();
  await expect(page.getByText(/Pending: joy/i)).toBeVisible();
  await page.getByLabel("Correct emotion").selectOption("fear");
  await expect(page.getByRole("button",{name:/Submit 1 Reviews/i})).toHaveCount(0);
  await page.getByRole("button",{name:/Confirm fear/i}).click();
  await expect(page.getByText(/Pending: fear/i)).toBeVisible();
  await page.getByRole("button",{name:"Undo",exact:true}).click();
  await expect(page.getByText(/Pending: fear/i)).toHaveCount(0);
  await page.getByRole("button",{name:/Confirm fear/i}).click();
  await page.getByRole("button",{name:"Next",exact:true}).click();
  await expect(page.getByText("audit-row-2")).toBeVisible();
  await expect(page.getByLabel("Correct emotion")).toHaveValue("joy");
  await page.getByRole("button",{name:"Previous"}).click();
  await expect(page.getByLabel("Correct emotion")).toHaveValue("fear");
});

test("Harvester offers the US limits and displays the actual count",async ({page})=>{
  await page.addInitScript(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin"}));
  await page.goto("/");
  await page.route("**/api/connectors/harvest?*",r=>r.fulfill({body:"text\none",contentType:"text/csv",headers:{"X-Review-Count":"1"}}));
  await page.getByPlaceholder("Application ID or store URL").first().fill("https://play.google.com/store/apps/details?id=test.app");
  await page.getByRole("button",{name:"Scrape Data"}).click();
  for(const n of [50,100,250,500])await expect(page.getByRole("button",{name:n+" Reviews",exact:true})).toBeVisible();
  await page.getByRole("button",{name:"250 Reviews"}).click();
  await page.getByRole("button",{name:"Start Extraction"}).click();
  await expect(page.getByText(/Downloaded 1 of up to 250 reviews/)).toBeVisible();
});

test("History applies filters before paging; CSV uses all matching pages",async ({page})=>{
  await page.addInitScript(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",activeProjectId:"1"}));
  await page.route("**/api/user-history?*",r=>{
    const q = new URL(r.request().url()).searchParams;
    const n = Number(q.get("page"));
    const name=[q.get("scope"),q.get("emotion"),q.get("source"),n].join("/");
    return r.fulfill({json:{page:n,page_size:50,total_pages:10,total:499,items:[
      {id:String(n),text:name,emotion:"fear",timestamp:"2026-11-01",model_version:"v7"}
    ]}});
  });
  await page.goto("/history");
  await page.getByRole("button",{name:"Next",exact:true}).click();
  await expect(page.getByText("Showing 51–100 of 499 reviews")).toBeVisible();
  await page.getByLabel("Filter logs and CSV").selectOption("fear");
  await page.getByLabel("Source",{exact:true}).selectOption("csv_upload");
  await expect(page.getByText("history/fear/csv_upload/1")).toBeVisible();
  const req = page.waitForRequest("**/api/export/excel/1?*");
  await page.getByRole("button",{name:"Download Logs CSV"}).click();
  const params=new URL((await req).url()).searchParams;
  expect([params.get("scope"),params.get("emotion"),params.get("source"),params.get("limit"),params.has("page")])
    .toEqual(["history","fear","csv_upload","0",false]);
});

test("expired session discards the workspace",async ({page})=>{
  await page.goto("/login");
  await expect(page.locator('input[type="password"]')).toBeVisible();
  await page.evaluate(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",activeProjectId:"1"}));
  await page.route("**/api/projects/1",r=>r.fulfill({status:401,json:{detail:"Expired"}}));
  await page.goto("/history");
  await expect(page).toHaveURL(/login/);
  expect(await page.evaluate(()=>[localStorage.getItem("token"),localStorage.getItem("activeProjectId")])).toEqual([null,null]);
});

test("upload preview gates training, resets on tier change and sends only an ID", async ({page}) => {
  await page.addInitScript(() => Object.assign(localStorage, {
    token:"browser-test-token", role:"admin", username:"admin"
  }));
  const source = "upload_" + "a".repeat(32);
  let calls = 0;
  await page.route("**/api/datasets/preview?*", route => {
    expect(new URL(route.request().url()).searchParams.get("project_id")).toBe("0");
    if (!calls++) return route.fulfill({status:422,json:{detail:"Row 2: invalid emotion"}});
    return route.fulfill({json:{source, expires: Date.now()/1000+3600,
      total:2, accepted:1, duplicates:1, excluded:0, counts:{joy:1}, file_sha:"b".repeat(64)}});
  });
  await page.route("**/api/train?*", route => {
    const url = new URL(route.request().url());
    expect(url.searchParams.get("dataset_source")).toBe(source);
    expect(url.searchParams.get("project_id")).toBe("0");
    expect(url.searchParams.get("tier")).toBe("pro");
    expect(route.request().postData()).toBeFalsy();
    return route.fulfill({json:{message:"demo_pro_qa"}});
  });
  await page.goto("/admin/training");
  await expect(page.getByLabel("Select Workspace")).toHaveCount(0);
  await page.getByRole("button",{name:/Upload labeled CSV/}).click();
  const trigger = page.getByRole("button",{name:/trigger training/i});
  const upload = () => page.getByLabel("Upload training CSV").setInputFiles({
    name:"qa.csv",mimeType:"text/csv",buffer:Buffer.from("text,emotion\ntest,joy\nTEST,joy")});
  await upload();
  await expect(page.locator("section").getByRole("alert")).toContainText("Row 2: invalid emotion");
  await expect(trigger).toBeDisabled();
  await upload();
  await expect(page.getByText(/1 of 2 accepted/)).toBeVisible();
  await page.getByText("Pro",{exact:true}).click();
  await expect(trigger).toBeDisabled();
  await upload();
  await trigger.click();
  await expect(page.getByText(/Airflow queued: demo_pro_qa/)).toBeVisible();
  await expect(trigger).toBeDisabled();
});

test("training workspace is scoped to reviewed batches and never changes navigation", async ({page}) => {
  await page.addInitScript(() => Object.assign(localStorage, {
    token:"browser-test-token", role:"admin", username:"admin", activeProjectId:"1"
  }));
  const source = "upload_" + "c".repeat(32);
  const projects = [{id:1,name:"Test workspace"}, {id:2,name:"Review workspace"}];
  const fixed = "validated_50k_plus_100";
  await page.route("**/api/projects", route=>route.fulfill({json:projects}));
  await page.route("**/api/datasets", route=>route.fulfill({json:[{source:fixed,name:"Default dataset",count:50100}]}));
  await page.route("**/api/datasets/workspace?*", route=>{
    const id = new URL(route.request().url()).searchParams.get("project_id");
    return route.fulfill({json:id==="2"?[{name:"Short",count:99},{name:"Reviewed batch",count:101}]:[]});
  });
  await page.route("**/api/datasets/workspace/preview?*", route=>{
    const params = new URL(route.request().url()).searchParams;
    expect(params.get("project_id")).toBe("2");
    expect(params.get("dataset_name")).toBe("Reviewed batch");
    return route.fulfill({json:{source,expires:Date.now()/1000+3600,workspace_id:2,batch:"Reviewed batch",
      total:101,accepted:100,duplicates:0,excluded:1,counts:{joy:60,fear:40},file_sha:"f".repeat(64)}});
  });
  const dispatched: string[] = [];
  await page.route("**/api/train?*", route=>{
    const params = new URL(route.request().url()).searchParams;
    dispatched.push(params.get("project_id")+":"+params.get("dataset_source"));
    return route.fulfill({json:{message:"demo_"+dispatched.length}});
  });
  await page.goto("/admin/training");
  const select=page.getByRole("combobox",{name:"Select Workspace"});
  const train=page.getByRole("button",{name:/Trigger Training/i});
  await expect(select).toHaveCount(0);
  await train.click();
  await expect(page.getByText("Airflow queued: demo_1")).toBeVisible();
  await page.getByRole("button",{name:/Workspace Dataset/}).click();
  await expect(train).toBeDisabled();
  await select.selectOption("2");
  await expect(page.getByText(/At least 100 eligible/)).toBeVisible();
  await page.getByLabel("Audited dataset").selectOption("Short");
  await expect(page.getByText(/1 more needed before preview/)).toBeVisible();
  await expect(page.getByRole("button",{name:"Preview batch"})).toBeDisabled();
  await expect(train).toBeDisabled();
  const choose=async()=>{
    await page.getByLabel("Audited dataset").selectOption("Reviewed batch");
    await page.getByRole("button",{name:"Preview batch"}).click();
    await expect(page.getByText(/100 of 101 accepted/)).toBeVisible();
    await expect(train).toBeEnabled();
  };
  await choose();
  await select.selectOption("1");
  await expect(page.getByText(/No reviewed datasets yet/)).toBeVisible();
  await expect(page.getByText(/100 of 101 accepted/)).toHaveCount(0);
  await expect(train).toBeDisabled();
  await select.selectOption("2");
  await choose();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true);
  await train.click();
  await expect(page.getByText("Airflow queued: demo_2")).toBeVisible();
  await expect(train).toBeDisabled();
  expect(dispatched).toEqual(["0:"+fixed,"2:"+source]);
  expect(await page.evaluate(()=>localStorage.activeProjectId)).toBe("1");
  await page.getByRole("button",{name:/Upload labeled CSV/}).click();
  await expect(select).toHaveCount(0);
  await expect(train).toBeDisabled();
});

test("audit creates a named dataset and appends only to the selected workspace dataset", async ({page})=>{
  await page.addInitScript(()=>Object.assign(localStorage,{token:"fixture",role:"admin",username:"admin",activeProjectId:"1"}));
  await page.route("**/api/user-history?*",r=>r.fulfill({json:{page:1,page_size:50,total_pages:1,total:1,
    items:[{id:"abc",text:"Example",source_epoch:"a",emotion:"joy",timestamp:"2026-11-01"}]}}));
  const datasets=[{name:"December",count:96}];
  await page.route("**/api/correction/datasets?*",r=>{
    expect(new URL(r.request().url()).searchParams.get("project_id")).toBe("1");
    return r.fulfill({json:datasets});
  });
  const saved:string[]=[];
  await page.route("**/api/correction/submit-audit?*",r=>{
    const query=new URL(r.request().url()).searchParams;
    expect(r.request().postDataJSON()).toEqual(["abc"]);
    saved.push([query.get("project_id"),query.get("mode"),query.get("dataset_name")].join(":"));
    if (query.get("mode")==="create") datasets.push({name:"Second",count:1});
    return r.fulfill({json:{count:1,total:1,skipped:0}});
  });
  await page.goto("/");
  const open=async()=>{
    await page.getByRole("button",{name:/Confirm Joy/i}).click();
    await page.getByRole("button",{name:/Submit 1 Reviews/i}).click();
  };
  await open();
  const dialog=page.getByRole("dialog",{name:"Save confirmed reviews"});
  const input=dialog.getByLabel("Dataset name");
  const create=dialog.getByRole("button",{name:"Create dataset"});
  await input.fill(" December ");
  await expect(create).toBeDisabled();
  await expect(dialog.getByRole("alert")).toContainText("already exists");
  await input.fill("Second");
  await create.click();
  await expect(dialog).toBeHidden();
  await open();
  await dialog.getByRole("button",{name:"Add to existing"}).click();
  const append=dialog.getByRole("button",{name:"Add reviews"});
  await expect(append).toBeDisabled();
  const select=dialog.getByRole("combobox");
  await expect(select.locator("option")).toHaveCount(3);
  await select.selectOption("December");
  await expect(dialog.getByText(/96 saved/)).toBeVisible();
  expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  await append.click();
  await expect(dialog).toBeHidden();
  expect(saved).toEqual(["1:create:Second","1:append:December"]);
});
