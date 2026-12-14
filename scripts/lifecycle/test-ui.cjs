// Mock transport: test the real production frontend build with no cloud writes.
const {chromium}=require("../../frontend/node_modules/playwright");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch();
 try{
   const page=await browser.newPage({baseURL:"http://127.0.0.1:3100"});
   page.setDefaultTimeout(10000);
   const calls=[];
   let applied=false;
   const data="validated_15k_plus_100";
   await page.addInitScript(()=>{
     localStorage.setItem("token","fixture");
     localStorage.setItem("role","admin");
     localStorage.setItem("username","demo");
   });
   await page.route("**/api/**",async route=>{
     const url=new URL(route.request().url());
     const entries=[["1",applied?"Rollback":"Production"],["2",applied?"Production":"Candidate"],["3","Blocked"]];
     const result={
       "/api/projects":[{id:1,name:"Demo",uuid:"demo"}],
       "/api/datasets":[{source:data,name:"approved demo",count:15100}],
       "/api/models":entries.map(([version,current_stage])=>({name:"Basic-Emotion-15k-Demo",version,current_stage,metrics:{accuracy:.75,f1:.34}})),
       "/api/train":{message:"demo_123",status:"queued"},
       "/api/deploy-model":{status:"queued"}
     }[url.pathname];
     if(route.request().method()==="POST")calls.push(url);
     await route.fulfill({json:result || []});
   });
   page.on("dialog",d=>d.accept());
   const workspace=async()=>page.locator("select").filter({has:page.locator("option",{hasText:"Select Workspace"})}).first().selectOption("1");
   const button=name=>page.getByRole("button",{name,exact:true}).first();
   await page.goto("/admin/training");
   await workspace();
   await button(/trigger training/i).click();
   await page.getByText(/Airflow queued/).waitFor();
   assert.equal(calls.at(-1).searchParams.get("dataset_source"),data);
   for(const [action,v] of [["Promote","2"],["Rollback","1"]]){
     await page.goto("/admin/registry");
     await workspace();
     assert(await button("Blocked").isDisabled());
     await button(action).click();
     await page.getByText(/queued for GitOps/).waitFor();
     assert.equal(calls.at(-1).searchParams.get("version"),v);
     applied=true;
   }
   assert(!calls.some(u=>u.pathname==="/api/build-deploy"));
   console.log("PASS: Training, Promote, Blocked and Rollback; mock transport");
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
