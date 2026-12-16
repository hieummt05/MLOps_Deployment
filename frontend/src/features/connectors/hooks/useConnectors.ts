"use client";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import {apiErrorMessage} from "@/lib/api/client";
import * as connectorsApi from "@/features/connectors/api";
import * as workspacesApi from "@/features/workspaces/api";
import type { Connector, Project } from "@/types/domain";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

export function jobSummary(j:connectorsApi.Job){
  const counts = j.inserted == null ? j.saved+" saved (legacy)" :
    "Inserted "+j.inserted+" · Updated "+j.updated+" · Skipped "+j.skipped+" · Failed "+j.errors;
  return [j.status,"Collected "+j.total,"Processed "+j.processed,counts,j.message].filter(Boolean).join(" · ");
}
export function useConnectors() {
  const { user, loading: authLoading } = useAuth();

  const { activeProject, setActiveProject } = useProject();

  const router = useRouter();

  const searchParams = useSearchParams();
  const queryId = searchParams.get("id");
  const pid = queryId === null ? activeProject?.id : /^\d+$/.test(queryId) ? Number(queryId) : 0;
  const [loadError,setLoadError] = useState("");
  const request = useRef<AbortController | null>(null);
  const mounted = useRef(true);
  useEffect(()=>{mounted.current=true; return ()=>{mounted.current=false; request.current?.abort()}},[]);

  const [activeTab, setActiveTab] = useState<
    "crawlers" | "webhooks"
  >("crawlers");

  const [loading, setLoading] = useState(true);

  const [submitting, setSubmitting] = useState(false);

  const [status, setStats] = useState<{
    type: "success" | "error";
    msg: string;
  } | null>(null);

  const [syncing, setSyncing] = useState<number | null>(null);

  const [showApiKey, setShowApiKey] = useState(false);

  const [sources, setSources] = useState<Connector[]>([]);

  const [newAppId, setNewAppId] = useState("");

  const [newPlatform, setNewPlatform] = useState("Google Play");

  const [jobId,setJobId]=useState<string|null>(null);

  const [fullProject, setFullProject] = useState<Project | null>(null);

  const currentMode = fullProject?.monitor_strategy?.toUpperCase() || "NONE";

  const webhookUrl = fullProject?.uuid
    ? `${window.location.protocol}//${window.location.host}/api/collect/${fullProject.uuid}`
    : "Loading...";

  const webhookExample = JSON.stringify(
    {
      api_key: showApiKey && fullProject?.api_key || "YOUR_API_KEY",
      text: "Sản phẩm tuyệt vời, giao hàng nhanh!",
      user_id: "customer_123",
      timestamp: new Date().toISOString(),
      rating: 5,
      app_version: "2.1.0",
    },
    null,
    2,
  );

  const copyToClipboard = (text: string) => {
    if (!text || text.includes("•") || text.includes("Loading")) return;
    navigator.clipboard.writeText(text);
    setStats({ type: "success", msg: "Copied to clipboard!" });
    setTimeout(() => setStats(null), 3000);
  };

  const fetchData = useCallback(async () => {
    if(!mounted.current) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current=controller;
    const signal=controller.signal;
    setLoading(true);
    try {
      if (!pid || !Number.isSafeInteger(pid) || pid < 1) {
        setLoadError("Select a valid workspace first.");
        return;
      }
      const headers = { Authorization: "Bearer " + localStorage.getItem("token") };
      const params = { project_id: pid };

      const [sourcesRes, info, projectRes] = await Promise.all([
        connectorsApi.getApiConnectors({ headers, params, signal }),
        connectorsApi.sourceInfo({ headers, params, signal }),
        workspacesApi.getApiProjectsById(pid, { headers, signal }),
      ]);

      if(signal.aborted) return;
      if(projectRes.data.id !== pid) throw Error("Workspace mismatch");
      setLoadError("");
      setSources(sourcesRes.data || []);
      const job=info.data.job;
      if(job) setStats({type:["Failed","Partial"].includes(job.status)?"error":"success", msg:jobSummary(job)});
      if(job && ["Running","Pending"].includes(job.status)) {
        setJobId(job._id); setSyncing(job.connector_id);
      }
      if (projectRes.data) {
        setFullProject(projectRes.data);
        setActiveProject(projectRes.data);
        // Set initial tab based on strategy
        if (projectRes.data.monitor_strategy === "webhook")
          setActiveTab("webhooks");
        else setActiveTab("crawlers");
      }
    } catch (err) {
      if(!signal.aborted) setLoadError(apiErrorMessage(err,"Workspace unavailable"));
    } finally {
      if (!signal.aborted) setLoading(false);
    }
  }, [pid, setActiveProject]);

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      router.push("/login");
      return;
    }
    fetchData();
  }, [user, authLoading, fetchData, router]);

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    setSubmitting(true);
    try {
      const token = localStorage.getItem("token");
      await connectorsApi.postApiConnectors(null, {
        params: {
          platform: newPlatform,
          app_id: newAppId,
          project_id: fullProject!.id,
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      setNewAppId("");
      setStats({ type: "success", msg: "Application registered!" });
      fetchData();
    } catch (err) {
      setStats({ type: "error", msg: apiErrorMessage(err,"Failed to update") });
    } finally {
      setSubmitting(false);
    }
  };

  const handleChangeMode = async () => {
    if (
      !confirm(
        "Are you sure you want to change monitoring strategy? This will delete current connector configurations and reset your tracking mode.",
      )
    )
      return;

    setJobId(null); setSyncing(null);
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };

      // Backend call to reset strategy and delete connectors
      await workspacesApi.postApiProjectsByIdResetStrategy(
        fullProject!.id,
        null,
        { headers },
      );

      setSources([]);
      setStats({ type: "success", msg: "Monitoring strategy reset." });
      fetchData();
    } catch (err) {
      alert("Failed to reset strategy");
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async (connectorId: number) => {
    setSyncing(connectorId);
    try {
      const token = localStorage.getItem("token");
      const res = await connectorsApi.postApiConnectorsSyncById(
        connectorId,
        null,
        { headers: { Authorization: `Bearer ${token}` } },
      );
      setJobId(res.data.job_id);
      setStats({type:"success",msg:"Pending · waiting for crawler"});
    } catch (err) {
      setStats({type:"error",msg:apiErrorMessage(err,"Unable to start sync")});
      setSyncing(null);
    }
  };
  useEffect(()=>{
    setJobId(null); setSyncing(null); setStats(null);
  },[pid]);
  useEffect(()=>{
    if(!jobId) return;
    const pollRequest = new AbortController();
    let closed=false;
    let timer:ReturnType<typeof setTimeout>;
    const poll=async()=>{
      try {
        const {data:j}=await connectorsApi.getJob(jobId,{signal:pollRequest.signal,headers:{Authorization:"Bearer "+localStorage.getItem("token")},timeout:10000});
        if(closed)return;
        setStats({type:["Partial","Failed"].includes(j.status)?"error":"success",
          msg:jobSummary(j)});
        if(["Pending","Running"].includes(j.status)){
          timer=setTimeout(poll,2000);return;
        }
      }catch(err){
        if(closed)return;
        setStats({type:"error",msg:apiErrorMessage(err,"Cannot read sync status. Reopen to resume tracking.")});
      }
      setJobId(null);setSyncing(null);
    };
    void poll();
    return ()=>{closed=true;pollRequest.abort();clearTimeout(timer)};
  },[jobId]);

  const setStrategy = async (strategy: "crawler" | "webhook") => {
    try {
      const token = localStorage.getItem("token");
      await workspacesApi.putApiProjectsByIdConfig(fullProject!.id, null, {
        params: { monitor_strategy: strategy },
        headers: { Authorization: `Bearer ${token}` },
      });
      if (strategy === "webhook") {
        // Initialize default webhook source if needed (backend does this in create but if resetting it might need it)
        // Actually backend reset deletes all.
      }
      fetchData();
    } catch (err) {
      alert("Failed to set strategy");
    }
  };

  const handleDeleteSource = async (sourceId: number) => {
    const token = localStorage.getItem("token");
    await connectorsApi.deleteApiConnectorsById(sourceId, {
      headers: { Authorization: `Bearer ${token}` },
    });
    fetchData();
  };

  const handleTestPayload = async () => {
    const txt = (document.getElementById("sim-text") as HTMLInputElement).value;
    if (!txt) return alert("Enter text");
    if (!fullProject?.uuid) return alert("Credentials not ready.");
    try {
      const token = localStorage.getItem("token");
      await connectorsApi.postApiCollectById(
        fullProject.uuid,
        {
          api_key: fullProject.api_key,
          text: txt,
          timestamp: new Date().toISOString(),
          rating: 5,
          app_version: "1.0.0-test",
        },
        { headers: { Authorization: `Bearer ${token}` } },
      );
      alert("Data sent! This project will now have activity.");
      (document.getElementById("sim-text") as HTMLInputElement).value = "";
    } catch (err) {
      alert("Test failed.");
    }
  };

  return {
    setStrategy,
    handleDeleteSource,
    handleTestPayload,
    user,
    authLoading,
    activeProject,
    setActiveProject,
    router,
    searchParams,
    activeTab,
    loadError,
    setActiveTab,
    loading,
    setLoading,
    submitting,
    setSubmitting,
    status,
    setStats,
    syncing,
    setSyncing,
    showApiKey,
    setShowApiKey,
    sources,
    setSources,
    newAppId,
    setNewAppId,
    newPlatform,
    setNewPlatform,
    fullProject,
    setFullProject,
    currentMode,
    webhookUrl,
    webhookExample,
    copyToClipboard,
    fetchData,
    handleAddSource,
    handleChangeMode,
    handleSync,
  };
}
