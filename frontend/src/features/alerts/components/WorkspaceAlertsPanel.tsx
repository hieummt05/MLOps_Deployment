"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
import {
  BellRing,
  Loader2,
  Plus,
  Send,
  ShieldAlert,
  Ticket as TicketIcon,
  X,
  Zap,
} from "lucide-react";
export function WorkspaceAlertsPanel({
  name,
  handleSaveConfig,
  savingConfig,
  slackUrl,
  setSlackUrl,
  alertTemplates,
  setNewRule,
  newRule,
  handleAddRule,
  alertRules,
  handleDeleteRule,
  supportEmail,
  setSupportEmail,
  handleForwardTickets,
  forwarding,
  tickets,
  handleTestRule,
}: Pick<
  HubController,
  | "name"
  | "handleSaveConfig"
  | "savingConfig"
  | "slackUrl"
  | "setSlackUrl"
  | "alertTemplates"
  | "setNewRule"
  | "newRule"
  | "handleAddRule"
  | "alertRules"
  | "handleDeleteRule"
  | "supportEmail"
  | "setSupportEmail"
  | "handleForwardTickets"
  | "forwarding"
  | "tickets"
  | "handleTestRule"
>) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
      <div className="bg-slate-900 p-10 rounded-3xl shadow-2xl text-white">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-xl font-black tracking-tight flex items-center gap-3">
            <BellRing className="w-6 h-6 text-brand" /> Smart Alerts
          </h2>
          <button
            onClick={handleSaveConfig}
            disabled={savingConfig}
            className="bg-brand text-slate-900 px-4 py-2 rounded-xl font-black text-xs uppercase tracking-wider transition-all"
          >
            {savingConfig ? "Saving..." : "Save Config"}
          </button>
        </div>
        <div className="space-y-6">
          <div className="p-5 bg-white/5 rounded-2xl border border-white/10">
            <label className="block text-[11px] font-black text-slate-500 uppercase tracking-widest mb-2 pl-1">
              Slack Webhook URL
            </label>
            <input
              type="text"
              value={slackUrl}
              onChange={(e) => setSlackUrl(e.target.value)}
              placeholder="https://hooks.slack.com/services/..."
              className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2 text-xs text-slate-300 outline-none focus:ring-1 focus:ring-brand"
            />
          </div>
          {slackUrl && (
            <div className="space-y-4 animate-in fade-in slide-in-from-top duration-500 pt-4 border-t border-white/5">
              <div className="p-4 bg-white/5 rounded-2xl border border-white/5 mb-4">
                <p className="text-[11px] font-black text-slate-500 uppercase tracking-widest mb-3">
                  Quick Templates
                </p>
                <div className="flex flex-wrap gap-2">
                  {alertTemplates.map((t) => (
                    <button
                      key={t.name}
                      onClick={() =>
                        setNewRule({ name: t.name, threshold: t.threshold })
                      }
                      className="px-3 py-1.5 bg-white/10 hover:bg-brand hover:text-slate-900 rounded-lg text-[11px] font-black uppercase transition-all"
                    >
                      {t.name}
                    </button>
                  ))}
                </div>
              </div>
              <div className="flex gap-3">
                <input
                  type="text"
                  value={newRule.name}
                  onChange={(e) =>
                    setNewRule({ ...newRule, name: e.target.value })
                  }
                  placeholder="Rule Name"
                  className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-xs"
                />
                <input
                  type="number"
                  value={newRule.threshold}
                  onChange={(e) =>
                    setNewRule({
                      ...newRule,
                      threshold: parseInt(e.target.value),
                    })
                  }
                  placeholder="Threshold %"
                  className="w-24 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-xs"
                />
                <button
                  onClick={handleAddRule}
                  className="bg-white text-slate-900 p-2 rounded-xl hover:bg-slate-100"
                >
                  <Plus className="w-5 h-5" />
                </button>
              </div>
              <div className="space-y-2">
                {alertRules.map((rule) => (
                  <div
                    key={rule.id}
                    className="p-3 bg-white/5 rounded-xl border border-white/5 flex justify-between items-center group"
                  >
                    <div>
                      <p className="text-xs font-bold">{rule.name}</p>
                      <p className="text-[11px] text-slate-500 uppercase">
                        Trigger: {">"}
                        {rule.threshold}% Negative
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleTestRule(rule.id)}
                        className="opacity-0 group-hover:opacity-100 text-brand p-1 hover:bg-brand/10 rounded-lg transition-all"
                        title="Test Rule"
                      >
                        <Zap className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDeleteRule(rule.id)}
                        className="opacity-0 group-hover:opacity-100 text-rose-500 p-1 hover:bg-rose-500/10 rounded-lg"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="bg-white p-10 rounded-3xl border border-slate-100 shadow-sm flex flex-col">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-xl font-black text-slate-800 tracking-tight flex items-center gap-3">
            <TicketIcon className="w-6 h-6 text-brand" /> Ticket System
          </h2>
          <button
            onClick={handleSaveConfig}
            className="text-brand font-black text-xs uppercase hover:underline"
          >
            Update Email
          </button>
        </div>
        <div className="space-y-6 flex-1 flex flex-col">
          <div className="p-5 bg-slate-50 rounded-2xl border border-slate-100">
            <label className="block text-[11px] font-black text-slate-400 uppercase tracking-widest mb-2 pl-1">
              Support Destination Email
            </label>
            <input
              type="email"
              value={supportEmail}
              onChange={(e) => setSupportEmail(e.target.value)}
              placeholder="support@company.com"
              className="w-full bg-white border border-slate-100 rounded-xl px-4 py-2 text-xs font-bold outline-none"
            />
          </div>
          {supportEmail && (
            <div className="space-y-4 max-h-[400px] overflow-auto pr-2 animate-in fade-in duration-500 flex-1">
              <button
                onClick={handleForwardTickets}
                disabled={forwarding}
                className="w-full bg-rose-500 text-white py-4 rounded-2xl font-black uppercase text-xs tracking-widest hover:bg-rose-600 transition-all flex items-center justify-center gap-2 mb-4 shadow-lg shadow-rose-200"
              >
                {forwarding ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
                {forwarding
                  ? "Forwarding..."
                  : "Forward 100 Negative to Support"}
              </button>
              {tickets.length > 0 ? (
                tickets.map((t) => (
                  <div
                    key={t.id}
                    className="p-5 bg-slate-50 rounded-2xl border border-slate-100 group transition-all hover:bg-white hover:shadow-lg"
                  >
                    <p className="text-xs font-bold text-slate-700 mb-4 leading-relaxed italic">
                      &quot;{t.review_text}&quot;
                    </p>
                    <div className="flex justify-between items-center pt-4 border-t border-slate-100/50">
                      <span className="text-xs font-black text-rose-500 uppercase flex items-center gap-1.5">
                        <ShieldAlert className="w-3 h-3" /> Critical Feedback
                      </span>
                      <button
                        onClick={() => alert(`Forwarded to ${supportEmail}`)}
                        className="bg-slate-900 text-white px-4 py-2 rounded-xl text-[11px] font-black uppercase tracking-widest hover:bg-slate-800 transition-all flex items-center gap-2"
                      >
                        <Send className="w-3 h-3" /> Notify Support
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-20 text-center text-slate-300 italic text-sm font-medium border-2 border-dashed border-slate-50 rounded-5xl">
                  No pending tickets for this project.
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
