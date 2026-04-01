import { create } from 'zustand';
import type {
  AppState,
  MainTab,
  FieldDispatchMenu,
  FieldActivityMenu,
  VideoMenu,
  AISubTab,
  ActionPlanSubTab,
  AnalyzeResponse,
  BuildingRiskResponse,
  SOPContextResponse,
  ApiIncident,
  BuildingLedgerInfo,
} from '../types';

const useAppStore = create<AppState>((set) => ({
  activeTab: '재난정보',
  setActiveTab: (tab: MainTab) => set({ activeTab: tab }),

  activeFieldDispatchMenu: null,
  setActiveFieldDispatchMenu: (menu: FieldDispatchMenu) =>
    set({ activeFieldDispatchMenu: menu }),

  activeFieldActivityMenu: null,
  setActiveFieldActivityMenu: (menu: FieldActivityMenu) =>
    set({ activeFieldActivityMenu: menu }),

  activeVideoMenu: null,
  setActiveVideoMenu: (menu: VideoMenu) => set({ activeVideoMenu: menu }),

  openAISubTabs: ['상황평가'],
  toggleAISubTab: (tab: AISubTab) =>
    set((state) => {
      const isOpen = state.openAISubTabs.includes(tab);
      if (isOpen) {
        return { openAISubTabs: state.openAISubTabs.filter((t) => t !== tab) };
      } else {
        return { openAISubTabs: [...state.openAISubTabs, tab] };
      }
    }),

  activeActionPlanSubTab: '자원동원현황',
  setActiveActionPlanSubTab: (tab: ActionPlanSubTab) =>
    set({ activeActionPlanSubTab: tab }),

  isReassessing: false,
  setIsReassessing: (v: boolean) => set({ isReassessing: v }),

  rightSidebarOpen: true,
  toggleRightSidebar: () =>
    set((state) => ({ rightSidebarOpen: !state.rightSidebarOpen })),

  disasterDetailOpen: false,
  setDisasterDetailOpen: (v: boolean) => set({ disasterDetailOpen: v }),

  // API 데이터 상태
  analyzeResult: null,
  setAnalyzeResult: (r: AnalyzeResponse | null) => set({ analyzeResult: r }),

  buildingRisk: null,
  setBuildingRisk: (r: BuildingRiskResponse | null) => set({ buildingRisk: r }),

  sopContext: null,
  setSopContext: (r: SOPContextResponse | null) => set({ sopContext: r }),

  incidentList: [],
  setIncidentList: (list: ApiIncident[]) => set({ incidentList: list }),

  isLoading: false,
  setIsLoading: (v: boolean) => set({ isLoading: v }),

  buildingLedger: null,
  setBuildingLedger: (r: BuildingLedgerInfo | null) => set({ buildingLedger: r }),

  vworldKey: '',
  setVworldKey: (k: string) => set({ vworldKey: k }),
}));

export default useAppStore;
