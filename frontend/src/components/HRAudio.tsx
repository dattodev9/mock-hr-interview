"use client";

import { useEffect, useState } from "react";
import { fetchHRAudio } from "@/lib/api";

// <audio src> cannot send an Authorization header, so load the file as a blob.
export default function HRAudio({ path }: { path: string }) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let url: string | null = null;
    let cancelled = false;
    fetchHRAudio(path)
      .then((blob) => {
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        setSrc(url);
      })
      .catch(() => setFailed(true));
    return () => {
      cancelled = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [path]);

  if (failed) return <p className="text-xs text-red-700">Could not load the recording.</p>;
  if (!src) return <p className="text-xs text-slate-400">Loading recording...</p>;
  return <audio controls className="w-full h-10" src={src} />;
}
