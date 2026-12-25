import { useEffect, useRef } from "react";
import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";

import { useTitle } from "./components/useTitle";
import ServerNotice from "./features/server/ServerNotice";
import HistoryPage from "./pages/HistoryPage";
import ReportPage from "./pages/ReportPage";
import UploadPage from "./pages/UploadPage";

function NotFound() {
  useTitle("Page not found");
  return (
    <div className="space-y-4 text-center">
      <h1 className="text-3xl font-bold">Page not found</h1>
      <Link to="/" className="text-violet-300 underline">
        Go home
      </Link>
    </div>
  );
}

export default function App() {
  const { pathname } = useLocation();
  const main = useRef<HTMLElement>(null);
  const shown = useRef(pathname);

  // A new page starts at the top, for the eyes and for a screen reader.
  useEffect(() => {
    if (shown.current === pathname) return;
    shown.current = pathname;
    document.documentElement.scrollTop = 0;
    main.current?.focus({ preventScroll: true });
  }, [pathname]);

  return (
    <>
      <a
        href="#main"
        className="sr-only rounded-lg bg-violet-600 px-4 py-2 focus:not-sr-only focus:absolute focus:top-2 focus:left-2"
      >
        Skip to content
      </a>
      <header className="flex items-center justify-between border-b border-white/10 px-4 py-2 sm:px-6">
        <Link to="/" className="py-2 font-bold">
          ResumeLens AI
        </Link>
        <NavLink
          to="/reports"
          className="py-2 text-zinc-300 hover:text-white aria-[current=page]:text-white aria-[current=page]:underline"
        >
          History
        </NavLink>
      </header>
      <ServerNotice />
      <main id="main" ref={main} tabIndex={-1} className="px-4 py-8 outline-none sm:px-6 sm:py-12">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/reports" element={<HistoryPage />} />
          <Route path="/reports/:id" element={<ReportPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </>
  );
}
