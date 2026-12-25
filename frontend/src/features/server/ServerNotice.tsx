import { Loader2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { isServerUp } from "../../api/client";

const SLOW_MS = 3_000;
const RETRY_MS = 3_000;
const GIVE_UP_MS = 90_000;
// The free server sleeps after 15 idle minutes, so an old tab checks again.
const STALE_MS = 10 * 60_000;

/** Wakes a sleeping server early and says so while it does. */
export default function ServerNotice() {
  const [state, setState] = useState<"quiet" | "waking" | "down">("quiet");
  const [round, setRound] = useState(0);
  const upAt = useRef<number | null>(null);

  useEffect(() => {
    let stopped = false;
    let pause: ReturnType<typeof setTimeout>;
    const slow = setTimeout(() => setState("waking"), SLOW_MS);
    const deadline = Date.now() + GIVE_UP_MS;

    async function wake() {
      while (Date.now() < deadline) {
        const up = await isServerUp(deadline - Date.now());
        if (stopped) return;
        if (up) {
          upAt.current = Date.now();
          clearTimeout(slow);
          setState("quiet");
          return;
        }
        await new Promise((resolve) => (pause = setTimeout(resolve, RETRY_MS)));
      }
      clearTimeout(slow);
      setState("down");
    }
    void wake();

    return () => {
      stopped = true;
      clearTimeout(slow);
      clearTimeout(pause);
    };
  }, [round]);

  useEffect(() => {
    // Also fires when the file picker closes, which is before an upload.
    function checkAgain() {
      if (upAt.current === null || Date.now() - upAt.current < STALE_MS) return;
      upAt.current = null;
      setRound((value) => value + 1);
    }
    window.addEventListener("focus", checkAgain);
    return () => window.removeEventListener("focus", checkAgain);
  }, []);

  function retry() {
    setState("waking");
    setRound((value) => value + 1);
  }

  return (
    <div role="status" className="text-center text-sm text-amber-300">
      {state === "waking" && (
        <p className="flex items-center justify-center gap-2 px-4 py-3">
          <Loader2 aria-hidden size={16} className="shrink-0 animate-spin" />
          Waking up the server. This can take about a minute.
        </p>
      )}
      {state === "down" && (
        <p className="px-4 py-3">
          The server is not responding.{" "}
          <button type="button" onClick={retry} className="cursor-pointer underline">
            Try again
          </button>
        </p>
      )}
    </div>
  );
}
