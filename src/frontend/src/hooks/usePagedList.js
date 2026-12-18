import { useCallback, useEffect, useState } from "react";

import { extractErrorMessage } from "../api/client";

/**
 * Load a paginated, filterable list from an admin endpoint.
 *
 * `fetcher` receives `{ ...filters, limit, offset }` (empty filters are dropped).
 * Changing any filter returns to the first page.
 */
export default function usePagedList(fetcher, filters, pageSize = 15) {
  const filterKey = JSON.stringify(filters);
  const [page, setPage] = useState({ key: filterKey, offset: 0 });
  const [data, setData] = useState({ items: [], total: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadCount, setReloadCount] = useState(0);

  const offset = page.key === filterKey ? page.offset : 0;
  const setOffset = useCallback(
    (nextOffset) => setPage({ key: filterKey, offset: nextOffset }),
    [filterKey]
  );
  const reload = useCallback(() => setReloadCount((count) => count + 1), []);

  useEffect(() => {
    let cancelled = false;
    const params = Object.fromEntries(
      Object.entries(filters).filter(
        ([, value]) => value !== "" && value !== null && value !== undefined
      )
    );

    setLoading(true);
    setError("");
    fetcher({ ...params, limit: pageSize, offset })
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err, "Unable to load data."));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterKey, offset, pageSize, reloadCount]);

  // After deleting the last row of a later page, step back one page.
  useEffect(() => {
    if (!loading && data.items.length === 0 && offset > 0) {
      setOffset(Math.max(0, offset - pageSize));
    }
  }, [loading, data.items.length, offset, pageSize, setOffset]);

  return {
    items: data.items,
    total: data.total,
    offset,
    pageSize,
    loading,
    error,
    setOffset,
    reload,
  };
}
