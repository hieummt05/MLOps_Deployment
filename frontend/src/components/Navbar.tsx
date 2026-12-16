'use client';
import { useAuth } from '@/context/AuthContext';
import { useProject } from '@/context/ProjectContext';
import { clsx } from 'clsx';
import {
Activity,
ArrowLeftRight,
BarChart3,
History,
LayoutDashboard,
LogOut,
Menu,
Settings,
X,
Zap
} from 'lucide-react';
import Link from 'next/link';
import { usePathname,useRouter } from 'next/navigation';
import { useState } from 'react';

export default function Navbar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const { activeProject, setActiveProject } = useProject();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  if (pathname === '/login' || pathname === '/register') return null;

  const handleSwitchProject = () => {
    setActiveProject(null);
    router.push('/');
    setMobileMenuOpen(false);
  };

  const navLinks = [
    { href: '/', label: 'Dashboard', icon: LayoutDashboard, onClick: () => setActiveProject(null), 
      isActive: pathname === '/' && !activeProject },
    { href: '/analyze', label: 'Analysis', icon: BarChart3, 
      isActive: pathname === '/analyze' },
    { href: '/compare', label: 'Compare', icon: ArrowLeftRight, 
      isActive: pathname === '/compare' },
    { href: '/history', label: 'History', icon: History, 
      isActive: pathname === '/history' },
  ];

  const adminLinks = [
    { href: '/admin/registry', label: 'Model Hub', icon: Settings,
      isActive: pathname === '/admin/registry',
      activeClass: 'bg-brand text-white shadow-lg shadow-brand/20' },
    { href: '/admin/training', label: 'Training', icon: Zap,
      isActive: pathname === '/admin/training',
      activeClass: 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/20' },
  ];

  const isAdmin = ['admin', 'ai_engineer'].includes(user?.role || '');

  return (
    <>
      <nav className="bg-white shadow-sm border-b sticky top-0 z-[50]">
        <div className="container mx-auto px-4">
          <div className="flex justify-between gap-3 h-16 md:h-20 items-center">
            {/* Logo + Project Status */}
            <div className="flex min-w-0 items-center gap-3 2xl:gap-6">
              <div className="flex items-center gap-2 cursor-pointer" onClick={handleSwitchProject}>
                <Activity className="text-brand w-7 h-7 md:w-8 md:h-8" />
                <span className="font-bold text-lg md:text-xl tracking-tight text-gray-900">SentimentAI</span>
              </div>
              
              <div className="hidden md:flex min-w-0 items-center gap-2 px-3 py-2 bg-slate-50 border border-slate-100 rounded-2xl">
                <div className={clsx("w-2 h-2 shrink-0 rounded-full", activeProject ? "bg-brand animate-pulse" : "bg-slate-300")}></div>
                <span title={activeProject?.name} className="min-w-0 max-w-48 truncate text-sm font-bold text-slate-700">{activeProject ? activeProject.name : 'Global View'}</span>
                {activeProject && (
                  <button 
                    onClick={handleSwitchProject}
                    className="shrink-0 text-xs font-bold text-brand uppercase hover:underline border-l pl-3 border-slate-200"
                  >
                    Back to Hub
                  </button>
                )}
              </div>
            </div>

            {/* Desktop Navigation */}
            <div className="hidden xl:flex shrink-0 gap-2 items-center">
              <div className="flex items-center gap-1 bg-slate-100/50 p-1 rounded-2xl border border-slate-100">
                {navLinks.map((link) => (
                  <Link 
                    key={link.href}
                    href={link.href}
                    onClick={link.onClick}
                    className={clsx(
                      "flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider px-2 2xl:px-3 py-2 rounded-xl transition-all",
                      link.isActive ? "bg-white text-slate-900 shadow-sm shadow-slate-200" : "text-slate-500 hover:text-slate-800"
                    )}
                  >
                    <link.icon className="w-3.5 h-3.5" /> {link.label}
                  </Link>
                ))}

                {isAdmin && (
                  <>
                    <div className="w-px h-4 bg-slate-200 mx-1" />
                    {adminLinks.map((link) => (
                      <Link
                        key={link.href}
                        href={link.href}
                        className={clsx(
                          "flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider px-2 2xl:px-3 py-2 rounded-xl transition-all",
                          link.isActive ? link.activeClass : "text-slate-500 hover:text-brand"
                        )}
                      >
                        <link.icon className="w-3.5 h-3.5" /> {link.label}
                      </Link>
                    ))}
                  </>
                )}
              </div>

              {/* User section */}
              <div className="flex items-center gap-4 ml-1 pl-3 border-l">
                {user ? (
                  <div className="flex items-center gap-4">
                    <div className="flex flex-col items-end">
                      <p title={user.username} className="max-w-24 2xl:max-w-40 truncate text-xs font-bold text-gray-900 uppercase tracking-tight">{user.username}</p>
                      <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">{user.role}</p>
                    </div>
                    <button 
                      aria-label="Log out" onClick={logout}
                      className="p-2.5 bg-slate-50 hover:bg-red-50 text-slate-400 hover:text-red-500 rounded-xl transition-all border border-slate-100"
                    >
                      <LogOut className="w-5 h-5" />
                    </button>
                  </div>
                ) : (
                  <Link href="/login" className="bg-brand text-white px-6 py-2.5 rounded-xl font-bold text-sm shadow-lg shadow-brand/20 hover:opacity-90 transition-all">
                    Sign In
                  </Link>
                )}
              </div>
            </div>

            {/* Mobile hamburger button */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="xl:hidden p-2 rounded-xl bg-slate-50 border border-slate-100 text-slate-600 hover:bg-slate-100 transition-colors"
              aria-label="Toggle menu"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </nav>

      {/* Mobile Menu Overlay */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-[49] bg-black/20 backdrop-blur-sm xl:hidden" onClick={() => setMobileMenuOpen(false)} />
      )}

      {/* Mobile Slide-out Drawer */}
      <div className={clsx(
        "fixed top-0 right-0 h-full w-[300px] bg-white shadow-2xl z-[51] transform transition-transform duration-300 ease-out xl:hidden overflow-y-auto",
        mobileMenuOpen ? "translate-x-0" : "translate-x-full"
      )}>
        {/* Drawer Header */}
        <div className="flex items-center justify-between p-5 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <Activity className="text-brand w-6 h-6" />
            <span className="font-bold text-lg text-gray-900">Menu</span>
          </div>
          <button onClick={() => setMobileMenuOpen(false)} className="p-2 rounded-xl hover:bg-slate-50 text-slate-400">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Project Status (Mobile) */}
        <div className="px-5 py-4 border-b border-slate-50">
          <div className="flex items-center gap-3 px-4 py-3 bg-slate-50 border border-slate-100 rounded-xl">
            <div className={clsx("w-2 h-2 rounded-full", activeProject ? "bg-brand animate-pulse" : "bg-slate-300")}></div>
            <span className="min-w-0 break-all text-sm font-bold text-slate-700">{activeProject ? activeProject.name : 'Global View'}</span>
          </div>
          {activeProject && (
            <button 
              onClick={handleSwitchProject}
              className="mt-2 w-full text-xs font-bold text-brand uppercase text-center py-2 hover:bg-brand/5 rounded-lg transition-colors"
            >
              ← Back to Hub
            </button>
          )}
        </div>

        {/* Navigation Links (Mobile) */}
        <div className="p-5 space-y-1">
          <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-3 px-3">Navigation</p>
          {navLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => { link.onClick?.(); setMobileMenuOpen(false); }}
              className={clsx(
                "flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all",
                link.isActive 
                  ? "bg-slate-900 text-white shadow-sm" 
                  : "text-slate-600 hover:bg-slate-50"
              )}
            >
              <link.icon className="w-5 h-5" /> {link.label}
            </Link>
          ))}

          {isAdmin && (
            <>
              <div className="my-4 border-t border-slate-100" />
              <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-3 px-3">Admin</p>
              {adminLinks.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className={clsx(
                    "flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all",
                    link.isActive 
                      ? link.activeClass 
                      : "text-slate-600 hover:bg-slate-50"
                  )}
                >
                  <link.icon className="w-5 h-5" /> {link.label}
                </Link>
              ))}
            </>
          )}
        </div>

        {/* User section (Mobile) */}
        <div className="absolute bottom-0 left-0 right-0 p-5 border-t border-slate-100 bg-white">
          {user ? (
            <div className="flex items-center justify-between">
              <div>
                <p className="break-all text-sm font-bold text-gray-900">{user.username}</p>
                <p className="text-xs font-medium text-slate-400 uppercase">{user.role}</p>
              </div>
              <button 
                onClick={() => { logout(); setMobileMenuOpen(false); }}
                className="flex items-center gap-2 px-4 py-2.5 bg-red-50 text-red-500 rounded-xl font-semibold text-sm hover:bg-red-100 transition-colors"
              >
                <LogOut className="w-4 h-4" /> Log out
              </button>
            </div>
          ) : (
            <Link 
              href="/login" 
              onClick={() => setMobileMenuOpen(false)}
              className="block w-full text-center bg-brand text-white px-6 py-3 rounded-xl font-bold text-sm shadow-lg shadow-brand/20"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </>
  );
}
