"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { clearAuth, getUser } from "@/lib/auth";
import type { User } from "@/types";

const NAV_ITEMS = [
  {
    href: "/",
    label: "Dashboard",
    icon: (
      <path d="M3 3h7v9H3V3zm0 11h7v7H3v-7zm11 0h7v7h-7v-7zm0-11h7v9h-7V3z" />
    ),
  },
  {
    href: "/documents",
    label: "Documents",
    icon: (
      <path d="M6 2h9l5 5v15H6V2zm8 1.5V8h4.5L14 3.5zM8 12h8v1.5H8V12zm0 4h8v1.5H8V16z" />
    ),
  },
  {
    href: "/upload",
    label: "Upload",
    icon: <path d="M12 3l5 5h-3v7h-4V8H7l5-5zM5 19h14v2H5v-2z" />,
  },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    setUser(getUser());
  }, []);

  const handleLogout = () => {
    clearAuth();
    router.replace("/login");
  };

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname.startsWith(href);

  return (
    <aside className="flex w-64 flex-col border-r border-slate-200 bg-white">
      <div className="flex items-center gap-2 px-6 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 font-bold text-white">
          IQ
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-900">ContractIQ</p>
          <p className="text-xs text-slate-400">Contract Intelligence</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-2">
        {NAV_ITEMS.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
              isActive(item.href)
                ? "bg-brand-50 text-brand-700"
                : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
            }`}
          >
            <svg
              viewBox="0 0 24 24"
              className="h-5 w-5 fill-current"
              aria-hidden="true"
            >
              {item.icon}
            </svg>
            {item.label}
          </Link>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-4">
        {user && (
          <div className="mb-3 px-1">
            <p className="truncate text-sm font-medium text-slate-700">
              {user.email}
            </p>
            <p className="text-xs capitalize text-slate-400">{user.role}</p>
          </div>
        )}
        <button
          onClick={handleLogout}
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900"
        >
          Sign out
        </button>
      </div>
    </aside>
  );
}
