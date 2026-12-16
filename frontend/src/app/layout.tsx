import Navbar from '@/components/Navbar'
import { ToastProvider } from '@/components/ui/Toast'
import { AuthProvider } from '@/context/AuthContext'
import { ProjectProvider } from '@/context/ProjectContext'
import type { Metadata } from 'next'
import '@fontsource-variable/inter'
import './globals.css'

export const metadata: Metadata = {
  title: 'User Sentiment Analysis Platform',
  description: 'Enterprise-grade sentiment analysis for user feedback',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="font-sans min-h-screen antialiased">
        <AuthProvider>
          <ProjectProvider>
            <ToastProvider>
              <Navbar />
              <main className="container mx-auto mt-8 px-4">
                {children}
              </main>
            </ToastProvider>
          </ProjectProvider>
        </AuthProvider>
      </body>
    </html>
  )
}

