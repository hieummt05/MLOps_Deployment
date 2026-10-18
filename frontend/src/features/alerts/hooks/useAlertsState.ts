"use client";
import type { AlertRule, Ticket } from "@/types/domain";
import { useState } from "react";
export function useAlertsState() {
  const [forwarding, setForwarding] = useState(false);
  const [slackUrl, setSlackUrl] = useState("");
  const [supportEmail, setSupportEmail] = useState("");
  const [savingConfig, setSavingConfig] = useState(false);
  const [alertRules, setAlertRules] = useState<AlertRule[]>([]);
  const [newRule, setNewRule] = useState({ name: "", threshold: 10 });
  const [tickets, setTickets] = useState<Ticket[]>([]);
  return {
    forwarding,
    setForwarding,
    slackUrl,
    setSlackUrl,
    supportEmail,
    setSupportEmail,
    savingConfig,
    setSavingConfig,
    alertRules,
    setAlertRules,
    newRule,
    setNewRule,
    tickets,
    setTickets,
  };
}
