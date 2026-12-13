import { useSyncExternalStore } from "react";

export type Route = { page: "machines" } | { page: "machine"; id: number } | { page: "care" };

const listen = (change: () => void) => {
  window.addEventListener("hashchange", change);
  return () => window.removeEventListener("hashchange", change);
};

/** Adres çubuğu geri tuşu ve yenilemede aynı ekranı korur. */
export function useRoute(): Route {
  const hash = useSyncExternalStore(listen, () => window.location.hash, () => "");
  const machine = hash.match(/^#\/makine\/(\d+)$/);
  if (machine) return { page: "machine", id: Number(machine[1]) };
  return hash === "#/bakim" ? { page: "care" } : { page: "machines" };
}
