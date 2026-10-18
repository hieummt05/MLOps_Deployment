"use client";

import { useAuth } from "@/context/AuthContext";
import * as authApi from "@/features/auth/api";
import { apiErrorMessage } from "@/lib/api/client";
import { useState } from "react";

export function useLogin() {
  const [username, setUsername] = useState("");

  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const { login } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    const formData = new FormData();
    formData.append("username", username);
    formData.append("password", password);

    try {
      const response = await authApi.login(formData);
      login(response.data.access_token, response.data.role, username);
    } catch (err) {
      setError(apiErrorMessage(err, "Login failed"));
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
    login,
    handleSubmit,
  };
}
