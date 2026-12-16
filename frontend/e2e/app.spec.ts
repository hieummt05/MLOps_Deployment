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
  await prediction;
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
  test.fixme(
    isMobile,
    "Existing mobile model grid overlaps New Workspace; reproduced before refactor",
  );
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
  test.fixme(
    isMobile,
    "Existing mobile workspace toolbar overlaps export controls; see backlog",
  );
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
  await page.getByRole("button", { name: "CSV", exact: true }).click();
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
  const dialog = page.waitForEvent("dialog");
  finish();
  const error = await dialog;
  expect(error.message()).toBe("Fixture invalid CSV");
  await error.accept();
  await expect(submit).toBeEnabled();
});

test("bulk displays eight emotion counters and one label per row", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("token", "browser-test-token");
    localStorage.setItem("role", "admin");
    localStorage.setItem("username", "admin");
  });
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
    name: "fixture.csv", mimeType: "text/csv", buffer: Buffer.from("text\\nApp is so bad"),
  });
  await page.getByRole("button", {name: "Analyze Dataset", exact: true}).click();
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
