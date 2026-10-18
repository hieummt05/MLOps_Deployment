"use client";

import * as alertsApi from "@/features/alerts/api";
import type { HubActionContext } from "@/features/hub/types";
import * as workspacesApi from "@/features/workspaces/api";
export function useAlertsActions({
  activeProject,
  setSavingConfig,
  slackUrl,
  supportEmail,
  fetchData,
  newRule,
  name,
  setNewRule,
  setForwarding,
}: Pick<
  HubActionContext,
  | "activeProject"
  | "setSavingConfig"
  | "slackUrl"
  | "supportEmail"
  | "fetchData"
  | "newRule"
  | "name"
  | "setNewRule"
  | "setForwarding"
>) {
  const handleSaveConfig = async () => {
    if (!activeProject) return;
    setSavingConfig(true);
    try {
      const token = localStorage.getItem("token");
      await workspacesApi.putApiProjectsByIdConfig(activeProject.id, null, {
        params: { slack_webhook: slackUrl, support_email: supportEmail },
        headers: { Authorization: `Bearer ${token}` },
      });
      alert("Configuration saved!");
      fetchData();
    } catch (err) {
      alert("Save failed");
    } finally {
      setSavingConfig(false);
    }
  };

  const handleAddRule = async () => {
    if (!activeProject || !newRule.name) return;
    try {
      const token = localStorage.getItem("token");
      await alertsApi.createAlert(null, {
        params: {
          project_id: activeProject.id,
          name: newRule.name,
          threshold: newRule.threshold,
          channel: "Slack",
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      setNewRule({ name: "", threshold: 10 });
      fetchData();
    } catch (err) {
      alert("Failed to add rule");
    }
  };

  const handleDeleteRule = async (id: number) => {
    try {
      const token = localStorage.getItem("token");
      await alertsApi.deleteApiAlertsById(id, {
        headers: { Authorization: `Bearer ${token}` },
      });
      fetchData();
    } catch (err) {
      alert("Delete failed");
    }
  };

  const handleForwardTickets = async () => {
    if (!activeProject || !supportEmail)
      return alert("Please save a support email first.");
    setForwarding(true);
    try {
      const token = localStorage.getItem("token");
      const res = await alertsApi.postApiTicketsForward(null, {
        params: { project_id: activeProject.id },
        headers: { Authorization: `Bearer ${token}` },
      });
      alert(
        `Successfully forwarded ${res.data.forwarded_count} critical comments to ${supportEmail}`,
      );
    } catch (err) {
      alert("Forwarding failed. Check if SMTP is configured.");
    } finally {
      setForwarding(false);
    }
  };
  const handleTestRule = async (ruleId: number) => {
    try {
      const token = localStorage.getItem("token");
      const res = await alertsApi.postApiAlertsTestById(ruleId, null, {
        headers: { Authorization: `Bearer ${token}` },
      });
      alert(
        `Test success! Slack: ${res.data.slack_notified}, Email: ${res.data.email_notified}`,
      );
    } catch {
      alert("Test failed. Check your config.");
    }
  };
  return {
    handleTestRule,
    handleSaveConfig,
    handleAddRule,
    handleDeleteRule,
    handleForwardTickets,
  };
}
