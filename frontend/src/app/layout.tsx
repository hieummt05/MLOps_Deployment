import Navbar from '@/components/Navbar'
import { ToastProvider } from '@/components/ui/Toast'
import { AuthProvider } from '@/context/AuthContext'
import { ProjectProvider } from '@/context/ProjectContext'
import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({
  subsets: ['latin'],
  weight: ['300', '400', '500', '600', '700', '800', '900'],
  variable: '--font-inter',
  display: 'swap',
})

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
    <html lang="en" className={inter.variable}>
      <body className={`${inter.className} min-h-screen antialiased`}>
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

