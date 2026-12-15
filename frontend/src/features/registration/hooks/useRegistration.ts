"use client";

import * as authApi from "@/features/auth/api";
import { apiErrorMessage } from "@/lib/api/client";
import { useEffect, useState } from "react";

export function useRegistration() {
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [account, setAccount] = useState<{ username: string; role: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!ready || loading) return;
    const data = new FormData(e.currentTarget);
    setLoading(true);
    setError("");

    try {
      const response = await authApi.register(data);
      setAccount(response.data);
    } catch (err) {
      setError(apiErrorMessage(err, "Registration failed"));
    } finally {
      setLoading(false);
    }
  };
  return { ready, loading, error, account, handleSubmit };
}
