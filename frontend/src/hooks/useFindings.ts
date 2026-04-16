import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

export function useFindings(filters?: { type?: string; ticker?: string; min_confidence?: number }) {
  return useQuery({
    queryKey: ["findings", filters],
    queryFn: () => api.getFindings(filters),
    refetchInterval: 30000,
  });
}
