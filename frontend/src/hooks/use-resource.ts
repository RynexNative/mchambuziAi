import { useCallback, useEffect, useRef, useState } from "react";

export interface Resource<T> {
  data: T | undefined;
  error: unknown;
  loading: boolean;
  /** Load again now (keeps the current data on screen while loading). */
  reload: () => void;
  /** Replace the data locally, for example after a successful update. */
  setData: (data: T) => void;
}

interface Options<T> {
  /** Poll while this returns a delay in ms; return null to stop. */
  pollEvery?: (data: T) => number | null;
}

/**
 * Load data for a screen. `key` identifies what is loaded: when it changes, the data is
 * fetched again; `null` means "nothing to load yet". The loader receives an AbortSignal so
 * a request that is no longer needed is cancelled.
 */
export function useResource<T>(
  key: string | null,
  load: (signal: AbortSignal) => Promise<T>,
  options: Options<T> = {},
): Resource<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(key !== null);
  const [version, setVersion] = useState(0);
  const loadRef = useRef(load);
  const pollRef = useRef(options.pollEvery);

  useEffect(() => {
    loadRef.current = load;
    pollRef.current = options.pollEvery;
  });

  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;

    const run = async () => {
      setLoading(true);
      try {
        const result = await loadRef.current(controller.signal);
        if (controller.signal.aborted) return;
        setData(result);
        setError(null);
        const delay = pollRef.current?.(result) ?? null;
        if (delay !== null) timer = setTimeout(run, delay);
      } catch (caught) {
        if (controller.signal.aborted) return;
        setError(caught);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };
    void run();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [key, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { data, error, loading, reload, setData };
}
