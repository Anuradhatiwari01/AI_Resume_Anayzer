export function Loading({ text }: { text: string }) {
  return (
    <p role="status" className="text-center text-zinc-400">
      {text}
    </p>
  );
}

export function ErrorMessage({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="space-y-3 text-center">
      <p role="alert" className="text-red-400">
        {message}
      </p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="cursor-pointer rounded-xl border border-zinc-500 px-4 py-2 font-semibold hover:border-violet-400"
        >
          Try again
        </button>
      )}
    </div>
  );
}
