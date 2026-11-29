import { useEffect, useState } from "react";

export interface FetchState<T> {
  data?: T;
  error?: string;
  loading: boolean; // true while a request for the current choice is running
}

// Runs `load` whenever `choice` changes; `choice` must hold every input `load` uses.
// null means "nothing chosen yet", so nothing is sent.
// Each result remembers the choice it belongs to, so an old result or error never shows as current.
export function useKeyedFetch<T>(choice: string | null, load: () => Promise<T>): FetchState<T> {
  const [result, setResult] = useState<{ choice: string; data?: T; error?: string } | null>(null);

  useEffect(() => {
    if (choice === null) return;
    // The flag stops an older, slower response from overwriting the result for a newer choice.
    let ignore = false;
    load()
      .then((data) => {
        if (!ignore) setResult({ choice, data });
      })
      .catch((caught: Error) => {
        if (!ignore) setResult({ choice, error: caught.message });
      });
    return () => {
      ignore = true;
    };
    // `load` is a new function each render; `choice` already covers its inputs.
  }, [choice]); // eslint-disable-line react-hooks/exhaustive-deps

  const current = choice !== null && result?.choice === choice ? result : null;
  return { data: current?.data, error: current?.error, loading: choice !== null && !current };
}
