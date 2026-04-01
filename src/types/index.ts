// ─── UI 상태 타입 ─────────────────────────────────────────────
export type MainTab = '재난정보' | '현장출동' | '현장활동' | '영상분석' | 'AI지휘보좌';

export type FieldDispatchMenu =
  | '새옴터'
  | '부동산포털'
  | '소방활동자료조사'
  | '도로현황'
  | '국가물류'
  | '날씨누리'
  | null;

export type FieldActivityMenu =
  | 'SOP'
  | '소화전지도'
  | '위험물정보'
  | '사고대응시스템'
  | 'CARIS'
  | 'ERGBOOK'
  | null;

export type VideoMenu =
  | '드론'
  | '출동차량'
  | '무인소방로봇'
  | '고속도로'
  | '산불영상'
  | '3D입체화'
  | null;

export type AISubTab = '상황평가' | '대응목표' | '활동계획' | '대응평가';

export type ActionPlanSubTab = '자원동원현황' | '대응활동계획' | '화재영상' | '3d도면';

// ─── 도메인 모델 타입 ──────────────────────────────────────────
export interface Personnel {
  name: string;
  rank: string;
  unit: string;
}

export interface Vehicle {
  type: string;
  number: string;
  status: string;
}

export interface Casualty {
  type: '사망' | '부상' | '실종';
  count: number;
}

export interface PropertyDamage {
  amount: number;
  area: number;
}

export interface IncidentInfo {
  type: string;
  reportCount: number;
  reportTime: string;
  buildingName: string;
  address: string;
  usage: string;
  floors: string;
  area: number;
  completionYear: number;
  structure: string;
  ownerName: string;
  ownerPhone: string;
  reporterName: string;
  reporterPhone: string;
  reportDetails: string[];
  warnings: string[];
  engineCount: number;
  pumpCount: number;
  tankCount: number;
  personnelCount: number;
  casualties: Casualty[];
  propertyDamage: PropertyDamage;
}

// ─── API 응답 타입 ─────────────────────────────────────────────

export interface WeatherData {
  temperature: number | null;
  humidity: number | null;
  wind_speed: number | null;
  wind_direction: number | null;
  rainfall: number | null;
  sky: number | null;
  rain_type: number | null;
}

export interface LocationData {
  extracted_address: string | null;
  geocoded: boolean;
  lat: number | null;
  lng: number | null;
  full_address: string | null;
}

export interface MLData {
  risk_probability: number | null;
  ood: {
    is_ood: boolean;
    warnings: string[];
  } | null;
}

export interface CANCondition {
  tag: string;
  text: string;
}

export interface CANNeed {
  label: string;
  value: string;
}

export interface CANCard {
  stage: number | null;
  stage_label: string | null;
  stage_color: string | null;
  stage_kr: string | null;
  source: string | null;
  conditions: CANCondition[];
  actions: string[];
  needs: CANNeed[];
}

export interface SOPData {
  response_stage: number | null;
  stage_kr: string | null;
  reason: string | null;
  source: string | null;
  required_actions: string[];
  resources: string | null;
  command_level: string | null;
  sop_references: string[];
  confidence: string | null;
  guardrail_corrected?: boolean;
  disclaimer?: string | null;
}

export interface SimilarCase {
  id: string;
  similarity: number;
  risk_label: string | null;
  text: string | null;
  flags: string[];
}

export interface IncidentLabel {
  label: string;
  value: string | number | null;
  unit: string;
}

export interface ParsingData {
  source: string | null;
  confidence: number | null;
  incident_data: Record<string, unknown> | null;
  incident_labels: Record<string, IncidentLabel> | null;
  notes: string[];
  warnings: string[];
}

export interface AnalyzeResponse {
  status: string;
  elapsed_ms: number | null;
  incident_id: number | null;
  parsing: ParsingData | null;
  location: LocationData | null;
  weather: WeatherData | null;
  ml: MLData | null;
  sop: SOPData | null;
  can_card: CANCard | null;
  similar_cases: SimilarCase[];
}

export interface BuildingInfo {
  name: string | null;
  floors_above: number | null;
  floors_below: number | null;
  height_m: number | null;
  area_m2: number | null;
  total_area_m2: number | null;
  purpose_code: string | null;
  is_violation: boolean | null;
}

export interface HydrantInfo {
  distance_m: number | null;
  water_pressure: string | null;
  facility_type: string | null;
  center_name: string | null;
}

export interface BuildingRiskResponse {
  building: BuildingInfo | null;
  risk_score: number | null;
  risk_level: string | null;
  nearest_hydrant: HydrantInfo | null;
  commander_notes: string | null;
}

export interface SOPStage {
  stage: number;
  name: string;
  criteria: string;
  resources: string;
  commander: string;
}

export interface SOPContextResponse {
  content?: string | null;
  stages?: SOPStage[] | null;
  [key: string]: unknown;
}

export interface ApiIncident {
  id: number;
  reporter_text: string | null;
  address: string | null;
  status: string | null;
  created_at: string | null;
  can_card?: CANCard | null;
}

export interface IncidentDetailResponse {
  incident?: ApiIncident | null;
  can_card?: CANCard | null;
  ml?: MLData | null;
  sop?: SOPData | null;
  parsing?: ParsingData | null;
  location?: LocationData | null;
  weather?: WeatherData | null;
  similar_cases?: SimilarCase[];
  // server/main.py 형식
  mlResult?: {
    request_json: unknown;
    response_json: AnalyzeResponse | null;
    status: string;
  } | null;
  canCard?: CANCard | null;
  entities?: Array<{ entity_key: string; entity_value: string; confidence: number; source: string }>;
  sttChunks?: Array<{ seq: number; transcript_text: string; is_final: boolean }>;
}

export interface CctvItem {
  name: string;
  url: string;
  format: string;
  resolution: string;
  lat: number;
  lng: number;
  distance_km: number;
}

export interface BuildingLedgerInfo {
  platPlc: string | null;
  newPlatPlc: string | null;
  bldNm: string | null;
  mainPurpsCdNm: string | null;
  etcPurps: string | null;
  strctCdNm: string | null;
  roofCdNm: string | null;
  grndFlrCnt: number | null;
  ugrndFlrCnt: number | null;
  archArea: number | null;
  platArea: number | null;
  totArea: number | null;
  bcRat: number | null;
  vlRat: number | null;
  hhldCnt: number | null;
  useAprDay: string | null;
}

// ─── Zustand 스토어 상태 타입 ──────────────────────────────────
export interface AppState {
  activeTab: MainTab;
  setActiveTab: (tab: MainTab) => void;

  activeFieldDispatchMenu: FieldDispatchMenu;
  setActiveFieldDispatchMenu: (menu: FieldDispatchMenu) => void;

  activeFieldActivityMenu: FieldActivityMenu;
  setActiveFieldActivityMenu: (menu: FieldActivityMenu) => void;

  activeVideoMenu: VideoMenu;
  setActiveVideoMenu: (menu: VideoMenu) => void;

  openAISubTabs: AISubTab[];
  toggleAISubTab: (tab: AISubTab) => void;

  activeActionPlanSubTab: ActionPlanSubTab;
  setActiveActionPlanSubTab: (tab: ActionPlanSubTab) => void;

  isReassessing: boolean;
  setIsReassessing: (v: boolean) => void;

  rightSidebarOpen: boolean;
  toggleRightSidebar: () => void;

  disasterDetailOpen: boolean;
  setDisasterDetailOpen: (v: boolean) => void;

  // API 데이터
  analyzeResult: AnalyzeResponse | null;
  setAnalyzeResult: (r: AnalyzeResponse | null) => void;

  buildingRisk: BuildingRiskResponse | null;
  setBuildingRisk: (r: BuildingRiskResponse | null) => void;

  sopContext: SOPContextResponse | null;
  setSopContext: (r: SOPContextResponse | null) => void;

  incidentList: ApiIncident[];
  setIncidentList: (list: ApiIncident[]) => void;

  isLoading: boolean;
  setIsLoading: (v: boolean) => void;

  buildingLedger: BuildingLedgerInfo | null;
  setBuildingLedger: (r: BuildingLedgerInfo | null) => void;

  vworldKey: string;
  setVworldKey: (k: string) => void;
}
