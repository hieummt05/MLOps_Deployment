"use client";
import { StoreHelp } from "@/features/connectors/components/StoreHelp";
import {useState} from "react";
import { clsx } from "clsx";
import { ChevronRight, Loader2, X } from "lucide-react";

import type { HubController } from "../hooks/useHubController";
export function CreateWorkspaceModal({
  setShowCreate,
  handleCreate,
  name,
  setName,
  setMonitorType,
  monitorType,
  appId,
  setAppId,
  creating,
}: Pick<
  HubController,
  | "setShowCreate"
  | "handleCreate"
  | "name"
  | "setName"
  | "setMonitorType"
  | "monitorType"
  | "appId"
  | "setAppId"
  | "creating"
>) {
  const [store,setStore]=useState("Google Play");
  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xl z-[100] flex items-center justify-center p-6">
      <div className="bg-white w-full max-w-lg max-h-[92vh] overflow-y-auto rounded-3xl p-5 sm:p-12 shadow-2xl relative">
        <button
          onClick={() => setShowCreate(false)}
          className="absolute top-8 right-8 text-slate-300 hover:text-slate-900"
        >
          <X />
        </button>
        <h2 className="text-2xl sm:text-4xl font-black text-slate-900 mb-8 tracking-tight">
          New Workspace
        </h2>
        <form onSubmit={handleCreate} className="space-y-8">
          <div>
            <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3 pl-1">
              Project Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-6 py-4 bg-slate-50 border border-slate-100 rounded-2xl outline-none focus:ring-2 focus:ring-brand font-bold text-sm"
              placeholder="e.g. Spotify Main"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3 pl-1">
              Monitoring Strategy
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div
                onClick={() => setMonitorType("crawler")}
                className={clsx(
                  "p-5 rounded-2xl border-2 cursor-pointer transition-all",
                  monitorType === "crawler"
                    ? "border-brand bg-brand/5"
                    : "border-slate-50 bg-slate-50 hover:border-slate-200",
                )}
              >
                <p className="font-black text-xs mb-1">Public App</p>
                <p className="text-[11px] text-slate-400 uppercase font-bold">
                  Crawler Mode
                </p>
              </div>
              <div
                onClick={() => setMonitorType("webhook")}
                className={clsx(
                  "p-5 rounded-2xl border-2 cursor-pointer transition-all",
                  monitorType === "webhook"
                    ? "border-brand bg-brand/5"
                    : "border-slate-50 bg-slate-50 hover:border-slate-200",
                )}
              >
                <p className="font-black text-xs mb-1">Custom API</p>
                <p className="text-[11px] text-slate-400 uppercase font-bold">
                  Webhook Mode
                </p>
              </div>
            </div>
          </div>
          {monitorType === "crawler" && (
            <div className="animate-in slide-in-from-top duration-300">
              <select aria-label="Store" name="store" value={store} onChange={e=>{setStore(e.target.value);setAppId("")}} className="mb-4 rounded-xl w-full bg-slate-50 p-3 font-semibold">
                <option>Google Play</option><option>App Store</option>
              </select>
              <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3 pl-1">
                Application ID
              </label>
              <input
                type="text"
                value={appId}
                onChange={(e) => setAppId(e.target.value)}
                required placeholder={store==="App Store"?"324684580":"com.spotify.music"}
                className="w-full px-6 py-4 bg-slate-50 border border-slate-100 rounded-2xl outline-none font-bold text-sm"
              />
              <StoreHelp platform={store}/>
            </div>
          )}
          <div className="pt-6">
            <button
              type="submit"
              disabled={creating}
              className="w-full bg-slate-900 text-white px-6 py-5 rounded-2xl font-black text-xs uppercase tracking-widest hover:bg-slate-800 transition-all flex items-center justify-center gap-2 shadow-xl shadow-slate-200"
            >
              {creating ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <ChevronRight className="w-5 h-5" />
              )}{" "}
              Create Workspace
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
