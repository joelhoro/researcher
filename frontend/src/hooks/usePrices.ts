import { useQuery } from "@tanstack/react-query";
import axios from "axios";

export function usePrices(ticker: string) {
  return useQuery({
    queryKey: ["prices", ticker],
    enabled: Boolean(ticker),
    queryFn: async () => {
      const { data } = await axios.get("http://localhost:8000/api/prices", { params: { ticker } });
      return data;
    },
  });
}
