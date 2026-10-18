"use client";

import * as authApi from "@/features/auth/api";
import { apiErrorMessage } from "@/lib/api/client";
import { useState } from "react";

export function useRegistration() {
  const [username, setUsername] = useState("");

  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      // Gọi qua Ingress /api/register
      await authApi.postApiRegisterUsernameByIdPasswordByIdRoleUser(
        username,
        password,
      );
      setSuccess(true);
    } catch (err) {
      setError(apiErrorMessage(err, "Registration failed"));
    } finally {
      setLoading(false);
    }
  };
  return {
    username,
    setUsername,
    password,
    setPassword,
    loading,
    setLoading,
    error,
    setError,
    success,
    setSuccess,
    handleSubmit,
  };
}
