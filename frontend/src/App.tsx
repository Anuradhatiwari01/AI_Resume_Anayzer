import { Link, Route, Routes } from "react-router-dom";

import HistoryPage from "./pages/HistoryPage";
import ReportPage from "./pages/ReportPage";
import UploadPage from "./pages/UploadPage";

export default function App() {
  return (
    <>
      <header className="flex items-center justify-between border-b border-white/10 px-6 py-4">
        <Link to="/" className="font-bold">
          ResumeLens AI
        </Link>
        <Link to="/reports" className="text-zinc-300 hover:text-white">
          History
        </Link>
      </header>
      <main className="px-6 py-12">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/reports" element={<HistoryPage />} />
          <Route path="/reports/:id" element={<ReportPage />} />
          <Route
            path="*"
            element={
              <p className="text-center">
                Page not found.{" "}
                <Link to="/" className="text-violet-300 underline">
                  Go home
                </Link>
              </p>
            }
          />
        </Routes>
      </main>
    </>
  );
}
