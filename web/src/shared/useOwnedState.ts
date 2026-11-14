import { useCallback, useLayoutEffect, useRef, useState } from "react";
import type { Dispatch, SetStateAction } from "react";

/** Hide old values immediately; a returning owner key starts a new generation. */
export function useOwnedState<T>(
  owner: string,
  initialValue: T,
): [T, Dispatch<SetStateAction<T>>, () => boolean] {
  const [initial] = useState(() => initialValue);
  const [entry, setEntry] = useState(() => ({ owner, generation: 0, value: initial }));
  if (entry.owner !== owner) {
    setEntry({ owner, generation: entry.generation + 1, value: initial });
  }
  const generation = entry.generation;
  const active = useRef<{ owner: string; generation: number } | null>(null);
  useLayoutEffect(() => {
    active.current = { owner, generation };
    return () => { active.current = null; };
  }, [owner, generation]);
  const isCurrent = useCallback(
    () => active.current?.owner === owner && active.current.generation === generation,
    [owner, generation],
  );
  const setValue = useCallback<Dispatch<SetStateAction<T>>>((update) => {
    if (!isCurrent()) return;
    setEntry((current) => {
      if (current.owner !== owner || current.generation !== generation) return current;
      return {
        ...current,
        value: typeof update === "function"
          ? (update as (previous: T) => T)(current.value)
          : update,
      };
    });
  }, [owner, generation, isCurrent]);
  return [entry.owner === owner ? entry.value : initial, setValue, isCurrent];
}
