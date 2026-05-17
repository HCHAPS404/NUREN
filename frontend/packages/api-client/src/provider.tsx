import { createContext, useContext, useMemo, type ReactNode } from "react";
import { NurenApiClient, createApiClient, type ApiConfig } from "./index";

const ApiContext = createContext<NurenApiClient | null>(null);

interface ApiProviderProps {
  config?: Partial<ApiConfig>;
  children: ReactNode;
}

export function ApiProvider({ config, children }: ApiProviderProps) {
  const client = useMemo(() => createApiClient(config), [config?.baseUrl]);
  return <ApiContext.Provider value={client}>{children}</ApiContext.Provider>;
}

export function useApiClient(): NurenApiClient {
  const client = useContext(ApiContext);
  if (!client) {
    throw new Error("useApiClient must be used within an <ApiProvider>");
  }
  return client;
}
