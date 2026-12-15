"use client";
import { CheckCircle, Loader2, Lock, User as UserIcon } from "lucide-react";
import Link from "next/link";

import { useRegistration } from "./hooks/useRegistration";

export default function RegisterScreen() {
  const { ready, loading, error, account, handleSubmit } = useRegistration();
  if (account) {
    return (
      <div className="max-w-md mx-auto mt-16 bg-white p-8 rounded-2xl shadow-xl border border-gray-100 text-center">
        <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
        <h1 className="text-2xl font-bold mb-2">Account Created!</h1>
        <p className="text-gray-500 mb-6">
          Sign in as <strong>{account.username}</strong>.
          {account.role === "admin" && " You have temporary demo admin access."}
        </p>
        <Link
          href="/login"
          className="bg-brand text-white px-8 py-3 rounded-xl font-bold hover:bg-opacity-90 transition-all block text-center"
        >
          Go to Login
        </Link>
      </div>
    );
  }
  return (
    <div className="max-w-md mx-auto mt-16 bg-white p-8 rounded-2xl shadow-xl border border-gray-100">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Create Account</h1>
        <p className="text-gray-500">Join the SentimentAI MLOps community</p>
      </div>

      <form method="post" onSubmit={handleSubmit} className="space-y-6">
        <div>
          <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-2">
            Username
          </label>
          <div className="relative">
            <UserIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              id="username"
              name="username"
              autoComplete="username"
              maxLength={64}
              className="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-xl outline-none focus:ring-2 focus:ring-brand"
              placeholder="Pick a username"
              required
            />
          </div>
        </div>

        <div>
          <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">
            Password
          </label>
          <div className="relative">
            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="password"
              id="password"
              name="password"
              autoComplete="new-password"
              minLength={12}
              aria-describedby="password-hint"
              className="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-xl outline-none focus:ring-2 focus:ring-brand"
              placeholder="Create a strong password"
              required
            />
          </div>
          <p id="password-hint" className="mt-1 text-xs text-gray-500">
            At least 12 characters, up to 72 UTF-8 bytes.
          </p>
        </div>

        <div>
          <label htmlFor="invite" className="block text-sm font-medium text-gray-700 mb-2">
            Demo invite code
          </label>
          <input
            id="invite"
            name="invite"
            type="password"
            autoComplete="off"
            placeholder="Only required in demo mode"
            className="w-full px-4 py-3 border border-gray-200 rounded-xl outline-none focus:ring-2 focus:ring-brand"
          />
        </div>

        {error && <p role="alert" className="text-red-500 text-sm font-medium">{error}</p>}

        <button
          type="submit"
          disabled={!ready || loading}
          className="w-full bg-brand text-white py-3 rounded-xl font-bold hover:bg-opacity-90 transition-all flex items-center justify-center gap-2"
        >
          {loading ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            "Create Account"
          )}
        </button>

        <p className="text-center text-sm text-gray-500">
          Already have an account?{" "}
          <Link href="/login" className="text-brand font-bold hover:underline">
            Sign In
          </Link>
        </p>
      </form>
    </div>
  );
}
