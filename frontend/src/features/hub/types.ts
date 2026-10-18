import type { HubState } from "@/features/hub/hooks/useHubState";
export type HubActionContext = HubState & { fetchData: () => Promise<void> };
